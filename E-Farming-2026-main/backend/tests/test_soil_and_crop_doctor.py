import io
import time
import uuid
from decimal import Decimal

import jwt
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.main import app
from app.models import Base, Farm, UserProfile
from app.services.crop_doctor_service import analyze_crop_image
from ml.crop_doctor_pipeline import (
    ImageSample,
    split_samples_leakage_free,
    train_and_evaluate_from_directory,
)

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://soil-doctor-test.supabase.co"


def _make_token(user_id: str) -> str:
    return jwt.encode(
        {
            "sub": user_id,
            "email": "farmer@karnataka.example",
            "role": "authenticated",
            "aud": "authenticated",
            "iss": f"{SUPABASE_URL}/auth/v1",
            "exp": int(time.time()) + 600,
        },
        JWT_SECRET,
        algorithm="HS256",
    )


def _make_image_bytes(color=(34, 139, 34), fmt="JPEG", size=(64, 64)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture()
def soil_doctor_env():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    farmer_a_id = "11111111-1111-1111-1111-111111111111"
    farmer_b_id = "22222222-2222-2222-2222-222222222222"

    with TestingSession() as db:
        db.add_all(
            [
                UserProfile(id=uuid.UUID(farmer_a_id), full_name="Farmer A"),
                UserProfile(id=uuid.UUID(farmer_b_id), full_name="Farmer B"),
            ]
        )
        db.flush()
        farm_a = Farm(
            user_id=uuid.UUID(farmer_a_id),
            name="Mandya Plot",
            district="Mandya",
            taluk="Mandya",
            land_area=Decimal("2.0"),
            area_unit="acres",
            area_acres=Decimal("2.0"),
            irrigation_type="canal",
        )
        db.add(farm_a)
        db.commit()
        farm_a_id = str(farm_a.id)

    def _get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    settings = Settings(
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        LLM_API_KEY=None,
    )
    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield {
            "Session": TestingSession,
            "settings": settings,
            "farm_a_id": farm_a_id,
            "headers_a": {"Authorization": f"Bearer {_make_token(farmer_a_id)}"},
            "headers_b": {"Authorization": f"Bearer {_make_token(farmer_b_id)}"},
        }
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_soil_reference_crud_interpretations_and_ownership(soil_doctor_env) -> None:
    """Test SHC reference ranges, micronutrient persistence, interpretation, and 403 isolation."""
    ref = client.get("/api/v1/soil/reference")
    assert ref.status_code == 200
    assert "Soil Health Card" in ref.json()["source_attribution"]
    assert "does not prescribe fertilizer dosages" in ref.json()["dosage_disclaimer"]

    create_resp = client.post(
        "/api/v1/soil",
        headers=soil_doctor_env["headers_a"],
        json={
            "farm_id": soil_doctor_env["farm_a_id"],
            "sample_date": "2026-12-01",
            "soil_health_card_number": "KA-MDY-001",
            "ph_level": 5.6,
            "ec_ds_m": 0.45,
            "organic_carbon_pct": 0.42,
            "nitrogen_kg_ha": 240.0,
            "phosphorus_kg_ha": 18.0,
            "potassium_kg_ha": 190.0,
            "micronutrients": {
                "sulphur_ppm": 8.5,
                "zinc_ppm": 0.45,
                "iron_ppm": 5.0,
                "boron_ppm": 0.6,
                "copper_ppm": 0.3,
                "manganese_ppm": 1.5,
            },
            "lab_source": "Mandya KVK",
        },
    )
    assert create_resp.status_code == 201
    body = create_resp.json()
    ratings = {item["parameter"]: item["rating"] for item in body["interpretations"]}
    assert ratings["ph_level"] == "Moderately Acidic"
    assert ratings["organic_carbon_pct"] == "Low"
    assert ratings["nitrogen_kg_ha"] == "Low"
    assert ratings["phosphorus_kg_ha"] == "Medium"
    assert ratings["zinc_ppm"] == "Deficient"
    assert body["micronutrients"]["zinc_ppm"] == 0.45

    record_id = body["id"]
    list_a = client.get("/api/v1/soil", headers=soil_doctor_env["headers_a"])
    assert list_a.status_code == 200
    assert len(list_a.json()["items"]) == 1

    # Cross-farmer isolation
    assert client.get("/api/v1/soil", headers=soil_doctor_env["headers_b"]).json()["items"] == []
    assert (
        client.get(
            f"/api/v1/soil?farm_id={soil_doctor_env['farm_a_id']}",
            headers=soil_doctor_env["headers_b"],
        ).status_code
        == 403
    )
    assert client.delete(f"/api/v1/soil/{record_id}", headers=soil_doctor_env["headers_b"]).status_code == 403

    assert client.delete(f"/api/v1/soil/{record_id}", headers=soil_doctor_env["headers_a"]).status_code == 204


def test_crop_doctor_honest_model_status_validation_and_unsupported_crops(soil_doctor_env) -> None:
    """Test model-info honesty, invalid upload rejection, unsupported Karnataka crop, and un-trained Tomato."""
    info = client.get("/api/v1/crop-doctor/model-info")
    assert info.status_code == 200
    info_body = info.json()
    assert info_body["model_trained"] is False
    assert "Arecanut" in info_body["unsupported_karnataka_crops"]
    assert {d["name"] for d in info_body["datasets"]} == {"PlantVillage", "PlantDoc"}

    # Reject non-image file
    bad_file = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=soil_doctor_env["headers_a"],
        data={"crop_name": "Tomato"},
        files={"file": ("evil.txt", b"not an image", "text/plain")},
    )
    assert bad_file.status_code == 422

    # Unsupported Karnataka crop (Arecanut)
    img_bytes = _make_image_bytes(fmt="JPEG")
    areca = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=soil_doctor_env["headers_a"],
        data={"crop_name": "Arecanut", "farm_id": soil_doctor_env["farm_a_id"]},
        files={"file": ("areca_leaf.jpg", img_bytes, "image/jpeg")},
    )
    assert areca.status_code == 201
    areca_body = areca.json()
    assert areca_body["supported_crop"] is False
    assert areca_body["status"] == "unsupported_crop"
    assert areca_body["predicted_condition"] is None
    assert "NOT covered by PlantVillage or PlantDoc" in areca_body["limitations_note"]

    # Supported crop (Tomato) without a trained model must NOT fabricate prediction
    tomato = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=soil_doctor_env["headers_a"],
        data={"crop_name": "Tomato"},
        files={"file": ("tomato_leaf.png", _make_image_bytes(fmt="PNG"), "image/png")},
    )
    assert tomato.status_code == 201
    tomato_body = tomato.json()
    assert tomato_body["supported_crop"] is True
    assert tomato_body["model_trained"] is False
    assert tomato_body["status"] == "model_not_trained"
    assert tomato_body["predicted_condition"] is None
    assert tomato_body["image_summary"]["preprocessed_size"] == "224x224 RGB"

    # Cross-farmer delete blocked
    rec_id = tomato_body["record_id"]
    assert (
        client.delete(
            f"/api/v1/crop-doctor/records/{rec_id}",
            headers=soil_doctor_env["headers_b"],
        ).status_code
        == 403
    )


def test_ml_pipeline_leakage_free_split_evaluation_and_inference(soil_doctor_env, tmp_path) -> None:
    """Verify group-based split prevents duplicate leakage, computes metrics, and serves trained inference."""
    # 1. Verify duplicate group_ids never leak across train/val/test
    samples = [
        ImageSample(path=tmp_path / f"img_{i}.jpg", label="Healthy" if i % 2 == 0 else "Blight", group_id=f"grp_{i // 2}")
        for i in range(20)
    ]
    tr, va, te = split_samples_leakage_free(samples)
    assert {s.group_id for s in tr}.isdisjoint({s.group_id for s in va})
    assert {s.group_id for s in tr}.isdisjoint({s.group_id for s in te})
    assert {s.group_id for s in va}.isdisjoint({s.group_id for s in te})

    # 2. Train & evaluate on real synthetic image folders (green=healthy, brown=blight)
    dataset_dir = tmp_path / "dataset"
    healthy_dir = dataset_dir / "Tomato_healthy"
    blight_dir = dataset_dir / "Tomato_Early_blight"
    healthy_dir.mkdir(parents=True)
    blight_dir.mkdir(parents=True)

    for idx in range(10):
        Image.new("RGB", (48, 48), color=(20 + idx * 3, 180 - idx * 2, 30)).save(
            healthy_dir / f"h_{idx}.jpg"
        )
        Image.new("RGB", (48, 48), color=(150 + idx * 2, 90 - idx * 2, 40)).save(
            blight_dir / f"b_{idx}.jpg"
        )

    artifact_dir = tmp_path / "artifacts"
    report = train_and_evaluate_from_directory(dataset_dir, artifact_dir)
    assert report["model_trained"] is True
    test_metrics = report["test_metrics"]
    for key in ("accuracy", "precision_macro", "recall_macro", "f1_macro", "confusion_matrix"):
        assert key in test_metrics

    # 3. Run inference using the freshly trained artifact
    from types import SimpleNamespace
    from app.core.security import AuthenticatedUser

    Session = soil_doctor_env["Session"]
    with Session() as db:
        res = analyze_crop_image(
            current_user=AuthenticatedUser(user_id="11111111-1111-1111-1111-111111111111"),
            db=db,
            settings=soil_doctor_env["settings"],
            upload_file=SimpleNamespace(filename="leaf.jpg"),
            raw_bytes=_make_image_bytes(color=(30, 175, 30), fmt="JPEG"),
            crop_name="Tomato",
            artifact_dir=artifact_dir,
        )
        assert res.model_trained is True
        assert res.status == "analyzed"
        assert len(res.predictions) == 2
        assert res.predictions[0].condition == "Tomato_healthy"
        assert "NEVER provides a confirmed plant disease diagnosis" in res.diagnosis_disclaimer


def _make_textured_leaf_bytes(
    base_color=(40, 150, 45),
    spot_color=None,
    size=(320, 320),
    fmt="JPEG",
) -> bytes:
    """Create a synthetic textured leaf test image with veins and optional lesions."""
    from PIL import ImageDraw

    img = Image.new("RGB", size, color=(215, 220, 210))
    draw = ImageDraw.Draw(img)
    draw.ellipse([45, 35, size[0] - 45, size[1] - 35], fill=base_color, outline=(25, 90, 25), width=3)
    # Midrib and lateral veins so texture/sharpness metrics match a real subject
    cx = size[0] // 2
    draw.line([(cx, 40), (cx, size[1] - 40)], fill=(110, 190, 95), width=3)
    for y in range(80, size[1] - 70, 40):
        draw.line([(cx, y), (cx - 75, y - 22)], fill=(100, 180, 90), width=2)
        draw.line([(cx, y), (cx + 75, y - 22)], fill=(100, 180, 90), width=2)
    if spot_color is not None:
        for sx, sy, r in [(125, 130, 16), (185, 175, 20), (145, 220, 14)]:
            draw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=spot_color, outline=(95, 55, 20), width=2)
    buf = io.BytesIO()
    img.save(buf, format=fmt, quality=92)
    return buf.getvalue()


def test_gemini_vision_multimodal_diagnosis_quality_and_error_handling(soil_doctor_env, monkeypatch) -> None:
    """Verify actual image bytes are sent to Gemini Vision, poor/non-plant/healthy/diseased cases work, and errors never fake results."""
    import base64
    import json
    import httpx
    from app.services import crop_doctor_vision

    # Configure Gemini Vision key in settings for this test
    soil_doctor_env["settings"].LLM_API_KEY = "test-vision-api-key"
    soil_doctor_env["settings"].LLM_MODEL = "gemini-3.5-flash-lite"

    info = client.get("/api/v1/crop-doctor/model-info")
    assert info.status_code == 200
    assert info.json()["vision_ai_configured"] is True
    assert info.json()["local_model_trained"] is False
    assert "gemini-vision" in info.json()["analysis_engine"]

    # 1. Severely dark / blank image is flagged by pixel quality gate without inventing disease
    blank_dark = _make_image_bytes(color=(8, 8, 8), size=(320, 320), fmt="JPEG")
    poor_res = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=soil_doctor_env["headers_a"],
        data={"crop_name": "Auto-detect"},
        files={"file": ("dark_frame.jpg", blank_dark, "image/jpeg")},
    )
    assert poor_res.status_code == 201
    poor_body = poor_res.json()
    assert poor_body["quality_assessment"]["quality_status"] == "poor"
    assert poor_body["quality_assessment"]["retry_recommended"] is True
    assert poor_body["diagnosis"]["is_uncertain"] is True
    assert poor_body["confidence_score"] is None

    # 2. Diseased leaf upload sends actual base64 JPEG inlineData to Gemini Vision and preserves aspect/high res
    captured_requests = []

    class FakeVisionResp:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload

        def raise_for_status(self):
            if self.status_code >= 400:
                req = httpx.Request("POST", "https://generativelanguage.googleapis.com/mock")
                resp = httpx.Response(self.status_code, json=self._payload, request=req)
                raise httpx.HTTPStatusError("mock error", request=req, response=resp)

        def json(self):
            return self._payload

    def mock_diseased_post(url, headers=None, json=None, timeout=45.0):
        captured_requests.append({"url": url, "headers": headers, "json": json})
        diag_json = {
            "is_plant_visible": True,
            "visual_quality": "clear",
            "identified_crop": "Tomato",
            "crop_matches_selection": False,
            "condition_category": "disease",
            "primary_condition": "Suspected Early Blight (Alternaria solani)",
            "evidence_strength": "high",
            "is_uncertain": False,
            "visible_symptoms": ["Dark brown circular lesions with concentric rings on leaf lamina"],
            "diagnostic_reasoning": "Concentric brown target spots with chlorotic borders match early blight pattern.",
            "possible_causes": ["Fungal infection (Alternaria solani) favored by warm humid foliage"],
            "alternative_possibilities": ["Septoria leaf spot"],
            "prevention_methods": ["Remove lower senescent infected leaves", "Irrigate at root zone in morning"],
            "management_recommendations": ["Consult local Karnataka KVK/RSK before selecting any registered fungicide"],
            "additional_info_needed": [],
            "expert_consultation_note": "Verify severe spread with your nearest KVK or RSK agronomist.",
        }
        import json as _json

        return FakeVisionResp(
            200,
            {"candidates": [{"content": {"parts": [{"text": _json.dumps(diag_json)}]}}]},
        )

    monkeypatch.setattr(crop_doctor_vision.httpx, "post", mock_diseased_post)

    leaf_bytes = _make_textured_leaf_bytes(base_color=(45, 145, 45), spot_color=(110, 65, 25), size=(400, 300))
    dis_res = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=soil_doctor_env["headers_a"],
        data={"crop_name": "Paddy"},
        files={"file": ("field_photo.jpg", leaf_bytes, "image/jpeg")},
    )
    assert dis_res.status_code == 201
    dis_body = dis_res.json()
    assert len(captured_requests) == 1

    # Verify inlineData actually carries non-empty JPEG bytes (>224x224 preserved aspect ratio)
    parts = captured_requests[0]["json"]["contents"][0]["parts"]
    inline_part = next(p["inlineData"] for p in parts if "inlineData" in p)
    assert inline_part["mimeType"] == "image/jpeg"
    decoded_sent = base64.b64decode(inline_part["data"])
    with Image.open(io.BytesIO(decoded_sent)) as sent_img:
        assert sent_img.size == (400, 300)

    assert dis_body["status"] == "analyzed"
    assert dis_body["diagnosis"]["identified_crop"] == "Tomato"
    assert dis_body["diagnosis"]["crop_matches_selection"] is False
    assert dis_body["diagnosis"]["condition_category"] == "disease"
    assert dis_body["diagnosis"]["evidence_strength"] == "high"
    assert dis_body["confidence_score"] is None
    assert len(dis_body["diagnosis"]["visible_symptoms"]) == 1

    # Verify persisted record deserializes structured diagnosis cleanly in /records
    recs = client.get("/api/v1/crop-doctor/records", headers=soil_doctor_env["headers_a"])
    assert recs.status_code == 200
    items = recs.json()["items"]
    assert any(item["diagnosis"] and item["diagnosis"]["identified_crop"] == "Tomato" for item in items)

    # 3. Non-plant image reported honestly as non_plant / uncertain
    def mock_non_plant_post(url, headers=None, json=None, timeout=45.0):
        import json as _json

        return FakeVisionResp(
            200,
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": _json.dumps(
                                        {
                                            "is_plant_visible": False,
                                            "visual_quality": "clear",
                                            "identified_crop": "None (No crop visible)",
                                            "crop_matches_selection": False,
                                            "condition_category": "non_plant",
                                            "primary_condition": "No plant or crop leaf detected in image",
                                            "evidence_strength": "insufficient",
                                            "is_uncertain": True,
                                            "visible_symptoms": [],
                                            "diagnostic_reasoning": "Image does not show crop foliage or plant tissue.",
                                            "possible_causes": [],
                                            "alternative_possibilities": [],
                                            "prevention_methods": [],
                                            "management_recommendations": ["Upload a close-up photo of the affected crop leaf."],
                                            "additional_info_needed": ["Center the affected plant leaf in clear daylight."],
                                            "expert_consultation_note": "Share clear field leaf photos for screening.",
                                        }
                                    )
                                }
                            ]
                        }
                    }
                ]
            },
        )

    monkeypatch.setattr(crop_doctor_vision.httpx, "post", mock_non_plant_post)
    non_plant_res = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=soil_doctor_env["headers_a"],
        data={"crop_name": "Auto-detect"},
        files={"file": ("not_plant.jpg", leaf_bytes, "image/jpeg")},
    )
    assert non_plant_res.status_code == 201
    assert non_plant_res.json()["diagnosis"]["condition_category"] == "non_plant"
    assert non_plant_res.json()["diagnosis"]["is_uncertain"] is True
    assert non_plant_res.json()["quality_assessment"]["retry_recommended"] is True

    # 4. Upstream timeout returns 503 ai_timeout instead of silently inventing a fake diagnosis
    def mock_timeout_post(*args, **kwargs):
        raise httpx.ReadTimeout("upstream timeout")

    monkeypatch.setattr(crop_doctor_vision.httpx, "post", mock_timeout_post)
    timeout_res = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=soil_doctor_env["headers_a"],
        data={"crop_name": "Tomato"},
        files={"file": ("leaf.jpg", leaf_bytes, "image/jpeg")},
    )
    assert timeout_res.status_code == 503
    assert timeout_res.json()["error"]["code"] == "ai_timeout"

    # 5. Oversized (>5MB) image rejected securely with 422
    huge = b"\xff\xd8\xff" + (b"0" * (5 * 1024 * 1024 + 10))
    oversize_res = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=soil_doctor_env["headers_a"],
        data={"crop_name": "Tomato"},
        files={"file": ("huge.jpg", huge, "image/jpeg")},
    )
    assert oversize_res.status_code == 422

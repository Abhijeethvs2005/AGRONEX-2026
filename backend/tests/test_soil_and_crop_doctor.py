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

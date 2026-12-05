import json
import time
import uuid
from datetime import date
from decimal import Decimal

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.main import app
from app.models import Base, Crop, CropActivity, Farm, SoilRecord, UserProfile
from app.rag.ingestion import ingest_knowledge_base
from app.rag.llm import StructuredLLMOutput

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://rag-test.supabase.co"


def _make_token(user_id: str, email: str) -> str:
    return jwt.encode(
        {
            "sub": user_id,
            "email": email,
            "role": "authenticated",
            "aud": "authenticated",
            "iss": f"{SUPABASE_URL}/auth/v1",
            "exp": int(time.time()) + 600,
        },
        JWT_SECRET,
        algorithm="HS256",
    )


@pytest.fixture()
def rag_env():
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

    settings = Settings(
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        LLM_API_KEY="test-backend-only-llm-key",
        LLM_MODEL="gemini-2.5-flash",
    )

    with TestingSession() as db:
        stats = ingest_knowledge_base(db=db, settings=settings, with_embeddings=False)
        assert stats["chunks_ingested"] >= 4

        db.add_all(
            [
                UserProfile(
                    id=uuid.UUID(farmer_a_id),
                    full_name="Mahesh Hegde",
                    email="mahesh@malnad.example",
                    district="Shivamogga",
                    taluk="Thirthahalli",
                    preferred_language="en",
                ),
                UserProfile(
                    id=uuid.UUID(farmer_b_id),
                    full_name="New Farmer Without Farms",
                    email="newbie@karnataka.example",
                    district="Tumakuru",
                    preferred_language="kn",
                ),
            ]
        )
        db.flush()

        farm_a = Farm(
            user_id=uuid.UUID(farmer_a_id),
            name="Malnad Arecanut Estate",
            district="Shivamogga",
            taluk="Thirthahalli",
            land_area=Decimal("3.0"),
            area_unit="acres",
            area_acres=Decimal("3.0"),
            soil_type="Laterite Soil",
            irrigation_type="drip",
        )
        db.add(farm_a)
        db.flush()

        crop_a = Crop(
            user_id=uuid.UUID(farmer_a_id),
            farm_id=farm_a.id,
            crop_name="Arecanut",
            variety="Mangala",
            season="Perennial",
            sowing_date=date(2024, 6, 15),
            planted_area_acres=Decimal("2.5"),
            growth_stage="Pre-bearing / Juvenile (1–4 Years)",
            status="active",
        )
        db.add(crop_a)
        db.flush()

        db.add(
            SoilRecord(
                user_id=uuid.UUID(farmer_a_id),
                farm_id=farm_a.id,
                sample_date=date(2026, 10, 10),
                ph_level=Decimal("5.40"),
                organic_carbon_pct=Decimal("0.68"),
                lab_source="Shivamogga KVK",
            )
        )
        db.add(
            CropActivity(
                user_id=uuid.UUID(farmer_a_id),
                crop_id=crop_a.id,
                activity_type="weeding",
                title="Basin mulching with dry fronds",
                scheduled_date=date(2026, 12, 6),
            )
        )
        db.commit()

        farm_a_id = str(farm_a.id)

    def _get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield {
            "farm_a_id": farm_a_id,
            "headers_a": {"Authorization": f"Bearer {_make_token(farmer_a_id, 'mahesh@malnad.example')}"},
            "headers_b": {"Authorization": f"Bearer {_make_token(farmer_b_id, 'newbie@karnataka.example')}"},
        }
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_assistant_requires_llm_key_and_never_fabricates(rag_env) -> None:
    """When LLM_API_KEY is unset, assistant returns 503 instead of fabricating an AI answer."""
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
    )
    resp = client.post(
        "/api/v1/assistant/chat",
        headers=rag_env["headers_a"],
        json={"message": "How do I manage soil moisture?", "language": "en"},
    )
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "ai_not_configured"


def test_rag_assistant_context_safety_missing_data_and_isolation(rag_env, monkeypatch) -> None:
    """Test farm-context chat, crop disease safety warning, missing farm context, Kannada, and 403 isolation."""
    captured_prompts = []

    def fake_llm_call(question, farm_memory, retrieved_chunks, history, language, settings):
        captured_prompts.append(
            {
                "question": question,
                "farm_memory": farm_memory,
                "sources": [c.source_document for c in retrieved_chunks],
                "history_len": len(history),
                "language": language,
            }
        )
        return StructuredLLMOutput(
            answer=f"[{language}] Grounded educational & farm-aware guidance for: {question}",
            recommendations=["Check drainage channels before monsoon showers."],
            warnings=[],
            uncertainty="",
            educational_vs_specific_note="General ICAR-CPCRI principles separated from your farm records.",
            consult_expert_recommended=False,
        )

    monkeypatch.setattr("app.services.assistant_service.generate_structured_rag_answer", fake_llm_call)

    # 1. Crop-specific + farm-context + disease warning test (Farmer A)
    res_a1 = client.post(
        "/api/v1/assistant/chat",
        headers=rag_env["headers_a"],
        json={
            "farm_id": rag_env["farm_a_id"],
            "message": "My Arecanut palms show Koleroga fruit rot risk. What should I do?",
            "language": "en",
        },
    )
    assert res_a1.status_code == 200
    body_a1 = res_a1.json()
    conv_a_id = body_a1["conversation_id"]

    # Prompt received Farmer A's farm, soil pH (5.4), and crop (Arecanut Mangala)
    prompt_info = captured_prompts[-1]
    assert prompt_info["farm_memory"]["farms"][0]["name"] == "Malnad Arecanut Estate"
    assert prompt_info["farm_memory"]["crops"][0]["crop_name"] == "Arecanut"
    assert prompt_info["farm_memory"]["soil_records"][0]["ph_level"] == 5.4
    assert "01_arecanut_cpcri.md" in prompt_info["sources"]

    # Safety guardrail enforced KVK consultation + unavailable weather/market uncertainty
    msg_a1 = body_a1["message"]
    assert msg_a1["consult_expert_recommended"] is True
    assert any("KVK" in w for w in msg_a1["warnings"])
    assert "weather" in msg_a1["uncertainty"].lower()
    assert "market" in msg_a1["uncertainty"].lower()
    assert len(msg_a1["sources"]) >= 1

    # 2. Follow-up in same conversation preserves history
    res_a2 = client.post(
        "/api/v1/assistant/chat",
        headers=rag_env["headers_a"],
        json={
            "conversation_id": conv_a_id,
            "message": "What about soil organic carbon on my plot?",
            "language": "en",
        },
    )
    assert res_a2.status_code == 200
    assert captured_prompts[-1]["history_len"] == 2

    # 3. Farmer B (missing farms, missing soil, Kannada language) -> gets missing-context uncertainty & zero Farmer A leakage!
    res_b = client.post(
        "/api/v1/assistant/chat",
        headers=rag_env["headers_b"],
        json={
            "message": "ನನ್ನ ಮಣ್ಣು ಮತ್ತು ಬೆಳೆ ಯೋಜನೆಗೆ ಸಾಮಾನ್ಯ ಸಲಹೆ ನೀಡಿ",
            "language": "kn",
        },
    )
    assert res_b.status_code == 200
    b_prompt = captured_prompts[-1]
    assert b_prompt["language"] == "kn"
    assert b_prompt["farm_memory"]["farms"] == []
    assert b_prompt["farm_memory"]["crops"] == []
    # Confirm zero leakage of Farmer A's farm/crop into Farmer B's prompt
    assert "Malnad Arecanut Estate" not in json.dumps(b_prompt["farm_memory"])
    assert "no_registered_farms" in res_b.json()["context_gaps"]
    assert "no_soil_records" in res_b.json()["context_gaps"]
    assert "No farm parcels are registered yet" in res_b.json()["message"]["uncertainty"]

    # 4. Unauthorized conversation & farm access checks (Farmer B -> Farmer A resources = 403)
    assert client.get(f"/api/v1/assistant/conversations/{conv_a_id}", headers=rag_env["headers_b"]).status_code == 403
    assert client.delete(f"/api/v1/assistant/conversations/{conv_a_id}", headers=rag_env["headers_b"]).status_code == 403
    assert (
        client.post(
            "/api/v1/assistant/chat",
            headers=rag_env["headers_b"],
            json={"conversation_id": conv_a_id, "message": "Leak history?"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/assistant/chat",
            headers=rag_env["headers_b"],
            json={"farm_id": rag_env["farm_a_id"], "message": "Leak farm?"},
        ).status_code
        == 403
    )

    # 5. Farmer A lists & deletes own conversation cleanly
    list_a = client.get("/api/v1/assistant/conversations", headers=rag_env["headers_a"])
    assert list_a.status_code == 200
    assert len(list_a.json()["items"]) == 1

    del_a = client.delete(f"/api/v1/assistant/conversations/{conv_a_id}", headers=rag_env["headers_a"])
    assert del_a.status_code == 204


def test_gemini_error_mapping_and_rag_error_isolation(rag_env, monkeypatch) -> None:
    """Verify clear error codes for key/model/quota/timeout/503/parse/RAG errors without leaking secrets."""
    import httpx

    secret_key = "test-secret-gemini-key-do-not-leak"
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        LLM_PROVIDER="gemini",
        LLM_MODEL="gemini-3.5-flash-lite",
        LLM_API_KEY=secret_key,
    )

    def _fake_response(status_code: int, payload: dict) -> httpx.Response:
        req = httpx.Request("POST", "https://generativelanguage.googleapis.com/v1beta/models/x:generateContent")
        return httpx.Response(status_code=status_code, json=payload, request=req)

    # 1. Invalid API key (400 API_KEY_INVALID)
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **kw: _fake_response(
            400,
            {
                "error": {
                    "code": 400,
                    "status": "INVALID_ARGUMENT",
                    "message": "API key not valid. Please pass a valid API key.",
                    "details": [{"reason": "API_KEY_INVALID"}],
                }
            },
        ),
    )
    r_key = client.post("/api/v1/assistant/chat", headers=rag_env["headers_a"], json={"message": "Ragi soil?"})
    assert r_key.status_code == 503
    assert r_key.json()["error"]["code"] == "ai_invalid_api_key"
    assert secret_key not in r_key.text

    # 2. Unsupported / deprecated model (404)
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **kw: _fake_response(
            404,
            {
                "error": {
                    "code": 404,
                    "status": "NOT_FOUND",
                    "message": "This model models/gemini-2.5-flash is no longer available to new users.",
                }
            },
        ),
    )
    r_model = client.post("/api/v1/assistant/chat", headers=rag_env["headers_a"], json={"message": "Ragi soil?"})
    assert r_model.status_code == 503
    assert r_model.json()["error"]["code"] == "ai_unsupported_model"

    # 3. Quota exceeded (429)
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **kw: _fake_response(
            429,
            {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "Quota exceeded"}},
        ),
    )
    r_quota = client.post("/api/v1/assistant/chat", headers=rag_env["headers_a"], json={"message": "Ragi soil?"})
    assert r_quota.status_code == 429
    assert r_quota.json()["error"]["code"] == "ai_quota_exceeded"

    # 4. Network timeout
    def _raise_timeout(*a, **kw):
        raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(httpx, "post", _raise_timeout)
    r_timeout = client.post("/api/v1/assistant/chat", headers=rag_env["headers_a"], json={"message": "Ragi soil?"})
    assert r_timeout.status_code == 503
    assert r_timeout.json()["error"]["code"] == "ai_timeout"

    # 5. Gemini 503 unavailable (retries once then returns ai_provider_unavailable)
    monkeypatch.setattr("app.rag.llm.time.sleep", lambda _s: None)
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **kw: _fake_response(
            503,
            {"error": {"code": 503, "status": "UNAVAILABLE", "message": "high demand"}},
        ),
    )
    r_unavail = client.post("/api/v1/assistant/chat", headers=rag_env["headers_a"], json={"message": "Ragi soil?"})
    assert r_unavail.status_code == 503
    assert r_unavail.json()["error"]["code"] == "ai_provider_unavailable"

    # 6. Invalid JSON output format
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **kw: _fake_response(
            200,
            {"candidates": [{"content": {"parts": [{"text": "not-json"}]}}]},
        ),
    )
    r_bad_json = client.post("/api/v1/assistant/chat", headers=rag_env["headers_a"], json={"message": "Ragi soil?"})
    assert r_bad_json.status_code == 503
    assert r_bad_json.json()["error"]["code"] == "ai_invalid_response"

    # 7. Thought part skipped & fenced JSON parsed cleanly
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **kw: _fake_response(
            200,
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"thought": True, "text": "internal thought"},
                                {
                                    "text": '```json\n{"answer":"Ragi thrives in red loamy soils.","recommendations":["Sow in June-July"],"warnings":[],"uncertainty":"","educational_vs_specific_note":"General guidance","consult_expert_recommended":false}\n```'
                                },
                            ]
                        }
                    }
                ]
            },
        ),
    )
    r_ok = client.post("/api/v1/assistant/chat", headers=rag_env["headers_a"], json={"message": "Ragi soil?"})
    assert r_ok.status_code == 200
    assert "Ragi thrives" in r_ok.json()["message"]["content"]

    # 8. RAG retrieval failure is isolated and never reported as a Gemini failure
    monkeypatch.setattr(
        "app.services.assistant_service.retrieve_relevant_chunks",
        lambda **kw: (_ for _ in ()).throw(RuntimeError("corrupt local kb")),
    )
    r_rag = client.post("/api/v1/assistant/chat", headers=rag_env["headers_a"], json={"message": "Ragi soil?"})
    assert r_rag.status_code == 503
    assert r_rag.json()["error"]["code"] == "ai_rag_retrieval_error"

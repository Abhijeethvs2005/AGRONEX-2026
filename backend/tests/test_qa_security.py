import logging
import time
from decimal import Decimal
from types import SimpleNamespace

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limiter
from app.database.session import get_db
from app.main import app
from app.models import Base, Farm, MarketPriceRecord, UserProfile
from app.rag.llm import StructuredLLMOutput

client = TestClient(app)

JWT_SECRET = "qa-super-secret-jwt-token-must-never-leak-32b"
SUPABASE_URL = "https://qa-security.supabase.co"


def _make_token(user_id: str) -> str:
    return jwt.encode(
        {
            "sub": user_id,
            "email": "qa@karnataka.example",
            "role": "authenticated",
            "aud": "authenticated",
            "iss": f"{SUPABASE_URL}/auth/v1",
            "exp": int(time.time()) + 600,
        },
        JWT_SECRET,
        algorithm="HS256",
    )


@pytest.fixture()
def qa_env():
    rate_limiter.clear()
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

    farmer_id = "11111111-1111-1111-1111-111111111111"
    with TestingSession() as db:
        db.add(UserProfile(id=farmer_id if False else __import__("uuid").UUID(farmer_id), full_name="QA Farmer"))
        db.flush()
        db.add(
            Farm(
                user_id=__import__("uuid").UUID(farmer_id),
                name="QA Mandya Plot",
                district="Mandya",
                taluk="Mandya",
                land_area=Decimal("2.0"),
                area_unit="acres",
                area_acres=Decimal("2.0"),
                irrigation_type="canal",
            )
        )
        db.commit()

    def _get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    settings = Settings(
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_ANON_KEY="qa-anon-key",
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        LLM_API_KEY="qa-secret-llm-key",
    )
    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield TestingSession, farmer_id
    finally:
        rate_limiter.clear()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_cors_blocks_untrusted_origin_and_sql_injection_is_safe(qa_env):
    _, farmer_id = qa_env
    headers = {"Authorization": f"Bearer {_make_token(farmer_id)}"}

    # Untrusted origin must NOT receive Access-Control-Allow-Origin
    evil_cors = client.options(
        "/api/v1/farms",
        headers={
            "Origin": "https://evil-attacker.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert evil_cors.headers.get("access-control-allow-origin") is None

    # SQL injection payloads in query parameters must not error or alter schema
    sqli_payload = "'; DROP TABLE farms; --"
    res1 = client.get(f"/api/v1/market/prices?commodity={sqli_payload}", headers=headers)
    assert res1.status_code == 200
    res2 = client.get(f"/api/v1/assistant/knowledge?q={sqli_payload}")
    assert res2.status_code == 200
    assert client.get("/api/v1/farms", headers=headers).json()["total"] == 1


def test_file_upload_size_and_spoofed_magic_bytes_rejected(qa_env):
    _, farmer_id = qa_env
    headers = {"Authorization": f"Bearer {_make_token(farmer_id)}"}

    # Spoofed JPEG content-type with non-image payload
    spoofed = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=headers,
        data={"crop_name": "Tomato"},
        files={"file": ("shell.jpg", b"#!/bin/sh\nrm -rf /", "image/jpeg")},
    )
    assert spoofed.status_code == 422

    # Oversized > 5 MB file
    oversized_bytes = b"\xff\xd8\xff\xe0" + b"0" * (5 * 1024 * 1024 + 100)
    oversized = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=headers,
        data={"crop_name": "Tomato"},
        files={"file": ("huge.jpg", oversized_bytes, "image/jpeg")},
    )
    assert oversized.status_code == 422


def test_rate_limiting_on_auth_and_costly_endpoints(qa_env, monkeypatch):
    _, farmer_id = qa_env
    headers = {"Authorization": f"Bearer {_make_token(farmer_id)}"}

    monkeypatch.setattr(
        "app.services.auth_service.get_supabase_anon_client",
        lambda _s: SimpleNamespace(
            auth=SimpleNamespace(
                sign_in_with_password=lambda _p: SimpleNamespace(
                    user=SimpleNamespace(id=farmer_id, email="qa@karnataka.example"),
                    session=SimpleNamespace(
                        access_token=_make_token(farmer_id),
                        refresh_token="ref",
                        expires_in=3600,
                        token_type="bearer",
                    ),
                )
            )
        ),
    )

    # /auth/login allows 15 req/min; 16th returns 429
    for _ in range(15):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "qa@karnataka.example", "password": "Password123!"},
            headers={"X-Forwarded-For": "203.0.113.10"},
        )
        assert r.status_code == 200
    blocked_login = client.post(
        "/api/v1/auth/login",
        json={"email": "qa@karnataka.example", "password": "Password123!"},
        headers={"X-Forwarded-For": "203.0.113.10"},
    )
    assert blocked_login.status_code == 429
    assert blocked_login.headers.get("Retry-After") is not None
    assert blocked_login.json()["error"]["code"] == "rate_limit_exceeded"

    # /assistant/chat allows 30 req/min; 31st returns 429
    monkeypatch.setattr(
        "app.services.assistant_service.generate_structured_rag_answer",
        lambda **_kw: StructuredLLMOutput(answer="Check canal drainage."),
    )
    for _ in range(30):
        r = client.post(
            "/api/v1/assistant/chat",
            headers={**headers, "X-Forwarded-For": "203.0.113.11"},
            json={"message": "Paddy tip?"},
        )
        assert r.status_code == 200
    blocked_chat = client.post(
        "/api/v1/assistant/chat",
        headers={**headers, "X-Forwarded-For": "203.0.113.11"},
        json={"message": "Paddy tip?"},
    )
    assert blocked_chat.status_code == 429


def test_logs_and_errors_never_leak_tokens_or_secrets(qa_env, caplog):
    caplog.set_level(logging.INFO)
    secret_token = _make_token("11111111-1111-1111-1111-111111111111") + "-tampered"
    resp = client.get("/api/v1/farms", headers={"Authorization": f"Bearer {secret_token}"})
    assert resp.status_code == 401
    combined_logs = "\n".join(rec.getMessage() for rec in caplog.records)
    assert JWT_SECRET not in combined_logs
    assert JWT_SECRET not in resp.text
    assert secret_token not in combined_logs
    assert secret_token not in resp.text

import time
from typing import Any, Dict

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from jwt.algorithms import RSAAlgorithm
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthorizationError
from app.core.security import AuthenticatedUser, require_owner
from app.database.session import get_db
from app.main import app
from app.models import Base

client = TestClient(app)


def _override_sqlite_db():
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

    def _get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    return _get_db, engine


def test_auth_me_requires_bearer_token() -> None:
    """Protected route rejects missing or malformed Authorization headers with 401."""
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "authentication_error"


def test_auth_me_hs256_valid_and_expired_tokens() -> None:
    """Verify HS256 Supabase JWT validation for valid and expired tokens."""
    secret = "test-supabase-jwt-secret-at-least-32-bytes"
    supabase_url = "https://example-project.supabase.co"
    settings = Settings(
        SUPABASE_URL=supabase_url,
        SUPABASE_JWT_SECRET=secret,
        SUPABASE_JWT_AUDIENCE="authenticated",
    )
    _get_db, engine = _override_sqlite_db()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_db] = _get_db

    try:
        now = int(time.time())
        valid_token = jwt.encode(
            {
                "sub": "11111111-2222-3333-4444-555555555555",
                "email": "farmer@karnataka.example",
                "role": "authenticated",
                "aud": "authenticated",
                "iss": f"{supabase_url}/auth/v1",
                "exp": now + 300,
            },
            secret,
            algorithm="HS256",
        )

        ok_resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {valid_token}"},
        )
        assert ok_resp.status_code == 200
        body = ok_resp.json()
        assert body["user_id"] == "11111111-2222-3333-4444-555555555555"
        assert body["email"] == "farmer@karnataka.example"
        assert body["onboarding_completed"] is False

        expired_token = jwt.encode(
            {
                "sub": "11111111-2222-3333-4444-555555555555",
                "aud": "authenticated",
                "iss": f"{supabase_url}/auth/v1",
                "exp": now - 60,
            },
            secret,
            algorithm="HS256",
        )
        exp_resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        assert exp_resp.status_code == 401
        assert exp_resp.json()["error"]["code"] == "authentication_error"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_auth_me_rs256_jwks_verification(monkeypatch) -> None:
    """Verify RS256 Supabase JWT validation using JWKS public keys."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk: Dict[str, Any] = RSAAlgorithm.to_jwk(private_key.public_key(), as_dict=True)
    public_jwk["kid"] = "test-key-1"
    public_jwk["use"] = "sig"
    public_jwk["alg"] = "RS256"

    supabase_url = "https://jwks-example.supabase.co"
    settings = Settings(
        SUPABASE_URL=supabase_url,
        SUPABASE_JWT_AUDIENCE="authenticated",
    )

    class MockResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> Dict[str, Any]:
            return {"keys": [public_jwk]}

    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: MockResponse())
    _get_db, engine = _override_sqlite_db()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_db] = _get_db

    try:
        token = jwt.encode(
            {
                "sub": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
                "phone": "+919800000000",
                "role": "authenticated",
                "aud": "authenticated",
                "iss": f"{supabase_url}/auth/v1",
                "exp": int(time.time()) + 300,
            },
            private_key,
            algorithm="RS256",
            headers={"kid": "test-key-1"},
        )

        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["user_id"] == "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
        assert resp.json()["phone"] == "+919800000000"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_ownership_enforcement() -> None:
    """require_owner permits matching owner and rejects mismatched user_id."""
    user = AuthenticatedUser(user_id="farmer-123")
    require_owner("farmer-123", user)

    with pytest.raises(AuthorizationError):
        require_owner("other-farmer-999", user)

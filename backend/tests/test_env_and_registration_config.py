import time
import uuid
from types import SimpleNamespace

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import DEFAULT_ENV_FILE, Settings, get_settings
from app.core.rate_limit import rate_limiter
from app.database.session import _build_engine, check_database_connection, get_db, reset_engine_cache
from app.main import app
from app.models import Base, UserProfile

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://reg-config-test.supabase.co"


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


def test_default_env_file_resolves_to_backend_regardless_of_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert DEFAULT_ENV_FILE.name == ".env"
    assert DEFAULT_ENV_FILE.parent.name == "backend"
    assert DEFAULT_ENV_FILE.is_absolute()

    custom_env = tmp_path / "backend_custom.env"
    custom_env.write_text(
        "DATABASE_URL=postgresql://postgres.proj:pwd@aws-0-ap-south-1.pooler.supabase.com:5432/postgres\n"
        "SUPABASE_URL=https://proj.supabase.co\n",
        encoding="utf-8",
    )
    loaded = Settings(_env_file=custom_env)
    assert loaded.DATABASE_URL == (
        "postgresql+psycopg://postgres.proj:pwd@aws-0-ap-south-1.pooler.supabase.com:5432/postgres"
    )
    assert loaded.SUPABASE_URL == "https://proj.supabase.co"


def test_database_url_normalization_and_supabase_ssl():
    s_pg = Settings(DATABASE_URL="postgres://user:pass@db.abc.supabase.co:5432/postgres")
    assert s_pg.DATABASE_URL == "postgresql+psycopg://user:pass@db.abc.supabase.co:5432/postgres"

    engine = _build_engine(s_pg)
    assert engine is not None
    assert engine.dialect.name == "postgresql"
    engine.dispose()

    s_blank = Settings(DATABASE_URL="   ")
    assert s_blank.DATABASE_URL is None

    s_invalid = Settings(DATABASE_URL="not-a-valid-sqlalchemy-url")
    probe = check_database_connection(s_invalid)
    assert probe["configured"] is True
    assert probe["connected"] is False
    assert probe["status"] == "invalid"


def test_registration_end_to_end_and_conflict_handling(monkeypatch):
    rate_limiter.clear()
    reset_engine_cache()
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

    settings = Settings(
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_ANON_KEY="test-anon-key",
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
    )
    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings

    farmer_1_id = str(uuid.uuid4())
    farmer_2_id = str(uuid.uuid4())

    class FakeSupabaseAuth:
        def sign_up(self, payload):
            email = payload["email"]
            if email == "existing@karnataka.example":
                return SimpleNamespace(
                    user=SimpleNamespace(id=str(uuid.uuid4()), email=email, identities=[]),
                    session=None,
                )
            uid = farmer_1_id if email == "farmer1@karnataka.example" else farmer_2_id
            return SimpleNamespace(
                user=SimpleNamespace(
                    id=uid,
                    email=email,
                    role="authenticated",
                    identities=[{"id": "id-1"}],
                ),
                session=SimpleNamespace(
                    access_token=_make_token(uid, email),
                    refresh_token="refresh-1",
                    expires_in=3600,
                    token_type="bearer",
                ),
            )

    monkeypatch.setattr(
        "app.services.auth_service.get_supabase_anon_client",
        lambda _s: SimpleNamespace(auth=FakeSupabaseAuth()),
    )

    try:
        # 1. Successful registration creates Supabase user, persists UserProfile, returns verified JWT
        reg_ok = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Kiran Shetty",
                "email": "farmer1@karnataka.example",
                "phone": "+919845001122",
                "preferred_language": "en",
                "state": "Karnataka",
                "password": "StrongPassword1!",
            },
        )
        assert reg_ok.status_code == 201
        token = reg_ok.json()["session"]["access_token"]

        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["user_id"] == farmer_1_id
        assert me.json()["profile"]["full_name"] == "Kiran Shetty"

        with TestingSession() as db:
            saved = db.scalar(select(UserProfile).where(UserProfile.id == uuid.UUID(farmer_1_id)))
            assert saved is not None
            assert saved.email == "farmer1@karnataka.example"

        # 2. Existing email from Supabase GoTrue (empty identities) -> clean 409
        dup_email = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Duplicate Email",
                "email": "existing@karnataka.example",
                "preferred_language": "en",
                "state": "Karnataka",
                "password": "StrongPassword1!",
            },
        )
        assert dup_email.status_code == 409
        assert dup_email.json()["error"]["code"] == "email_already_registered"

        # 3. Duplicate phone constraint -> clean 409 conflict instead of 503
        dup_phone = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Second Farmer",
                "email": "farmer2@karnataka.example",
                "phone": "+919845001122",
                "preferred_language": "en",
                "state": "Karnataka",
                "password": "StrongPassword1!",
            },
        )
        assert dup_phone.status_code == 409
        assert dup_phone.json()["error"]["code"] == "account_conflict"
    finally:
        rate_limiter.clear()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()

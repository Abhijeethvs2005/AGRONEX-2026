import time
from types import SimpleNamespace

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.main import app
from app.models import Base, UserProfile

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://auth-test.supabase.co"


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
def isolated_env():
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
    try:
        yield TestingSession
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_unconfigured_supabase_never_fabricates_auth(isolated_env) -> None:
    """When Supabase credentials are missing, register/login return 503 rather than fake success."""
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "farmer@example.com",
            "password": "StrongPassword!123",
            "full_name": "Ramesh Gowda",
        },
    )
    assert reg.status_code == 503
    assert reg.json()["error"]["code"] == "auth_not_configured"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "farmer@example.com", "password": "StrongPassword!123"},
    )
    assert login.status_code == 503
    assert login.json()["error"]["code"] == "auth_not_configured"


def test_full_auth_onboarding_profile_and_cross_user_isolation(isolated_env, monkeypatch) -> None:
    """Test register, login, retrieve/update profile, onboarding, logout, and cross-user isolation."""
    farmer_a_id = "11111111-1111-1111-1111-111111111111"
    farmer_b_id = "22222222-2222-2222-2222-222222222222"
    token_a = _make_token(farmer_a_id, "ramesh@karnataka.example")
    token_b = _make_token(farmer_b_id, "lakshmi@karnataka.example")

    class FakeSupabaseAuth:
        def sign_up(self, payload):
            email = payload["email"]
            uid = farmer_a_id if "ramesh" in email else farmer_b_id
            tok = token_a if uid == farmer_a_id else token_b
            return SimpleNamespace(
                user=SimpleNamespace(id=uid, email=email, role="authenticated"),
                session=SimpleNamespace(access_token=tok, refresh_token="refresh-tok", token_type="bearer", expires_in=3600),
            )

        def sign_in_with_password(self, payload):
            if payload["password"] != "ValidPass123!":
                raise ValueError("Invalid login credentials")
            email = payload["email"]
            uid = farmer_a_id if "ramesh" in email else farmer_b_id
            tok = token_a if uid == farmer_a_id else token_b
            return SimpleNamespace(
                user=SimpleNamespace(
                    id=uid,
                    email=email,
                    role="authenticated",
                    user_metadata={"full_name": "Ramesh Gowda"},
                ),
                session=SimpleNamespace(access_token=tok, refresh_token="refresh-tok", token_type="bearer", expires_in=3600),
            )

    fake_client = SimpleNamespace(auth=FakeSupabaseAuth())
    monkeypatch.setattr("app.services.auth_service.get_supabase_anon_client", lambda _settings: fake_client)

    class FakeLogoutResp:
        status_code = 204

    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: FakeLogoutResp())

    # 1. Protected endpoints reject unauthenticated callers
    for method, path in [
        ("GET", "/api/v1/profile"),
        ("GET", "/api/v1/farms"),
        ("POST", "/api/v1/auth/logout"),
    ]:
        r = client.request(method, path)
        assert r.status_code == 401

    # 2. Register Farmer A & Farmer B
    reg_a = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ramesh@karnataka.example",
            "password": "ValidPass123!",
            "full_name": "Ramesh Gowda",
            "phone": "+919845000011",
            "preferred_language": "kn",
            "state": "Karnataka",
            "district": "Mandya",
            "village": "Kiragavalu",
        },
    )
    assert reg_a.status_code == 201
    reg_body = reg_a.json()
    assert reg_body["user_id"] == farmer_a_id
    assert reg_body["profile_initialized"] is True
    assert reg_body["session"]["access_token"] == token_a

    # Verify no password column/value exists on UserProfile model
    assert not hasattr(UserProfile, "password")
    assert not hasattr(UserProfile, "password_hash")

    reg_b = client.post(
        "/api/v1/auth/register",
        json={
            "email": "lakshmi@karnataka.example",
            "password": "ValidPass123!",
            "full_name": "Lakshmi Devi",
            "preferred_language": "en",
        },
    )
    assert reg_b.status_code == 201

    # 3. Login with bad password fails (401); valid password succeeds (200)
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "ramesh@karnataka.example", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": "ramesh@karnataka.example", "password": "ValidPass123!"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["user"]["user_id"] == farmer_a_id

    # 4. Retrieve profile via /auth/me and /profile
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    me_a = client.get("/api/v1/auth/me", headers=headers_a)
    assert me_a.status_code == 200
    assert me_a.json()["onboarding_completed"] is False

    prof_a = client.get("/api/v1/profile", headers=headers_a)
    assert prof_a.status_code == 200
    assert prof_a.json()["full_name"] == "Ramesh Gowda"

    # 5. Complete Farmer Onboarding (Profile + Initial Farm with Guntas conversion)
    onboard_resp = client.post(
        "/api/v1/profile/onboarding",
        headers=headers_a,
        json={
            "profile": {
                "full_name": "Ramesh Gowda",
                "phone": "+919845000011",
                "preferred_language": "kn",
                "state": "Karnataka",
                "district": "Mandya",
                "taluk": "Malavalli",
                "village": "Kiragavalu",
                "farming_experience_years": 12,
                "farmer_category": "small",
            },
            "farm": {
                "name": "Cauvery Canal Plot",
                "land_area": 100,
                "area_unit": "guntas",
                "location": "Kiragavalu, Malavalli Taluk, Mandya",
                "soil_type": "Red Sandy Loam",
                "irrigation_type": "canal",
                "latitude": 12.4125,
                "longitude": 77.0512,
            },
        },
    )
    assert onboard_resp.status_code == 201
    onboard_data = onboard_resp.json()
    assert onboard_data["profile"]["onboarding_completed"] is True
    assert onboard_data["profile"]["farming_experience_years"] == 12
    assert onboard_data["farm"]["area_unit"] == "guntas"
    assert float(onboard_data["farm"]["area_acres"]) == pytest.approx(2.5, abs=1e-4)
    farm_a_id = onboard_data["farm"]["id"]

    # 6. Update profile
    update_prof = client.put(
        "/api/v1/profile",
        headers=headers_a,
        json={
            "full_name": "Ramesh B. Gowda",
            "phone": "+919845000011",
            "preferred_language": "kn",
            "state": "Karnataka",
            "district": "Mandya",
            "taluk": "Malavalli",
            "village": "Kiragavalu",
            "farming_experience_years": 14,
            "farmer_category": "small",
        },
    )
    assert update_prof.status_code == 200
    assert update_prof.json()["full_name"] == "Ramesh B. Gowda"
    assert update_prof.json()["farming_experience_years"] == 14

    # 7. Cross-user isolation: Farmer B cannot read, list, update, or delete Farmer A's farm or profile
    b_farms = client.get("/api/v1/farms", headers=headers_b)
    assert b_farms.status_code == 200
    assert b_farms.json()["items"] == []

    b_get_a_farm = client.get(f"/api/v1/farms/{farm_a_id}", headers=headers_b)
    assert b_get_a_farm.status_code == 403

    b_put_a_farm = client.put(
        f"/api/v1/farms/{farm_a_id}",
        headers=headers_b,
        json={
            "name": "Hijacked Farm",
            "land_area": 1.0,
            "area_unit": "acres",
            "location": "Hassan",
            "irrigation_type": "rainfed",
        },
    )
    assert b_put_a_farm.status_code == 403

    b_del_a_farm = client.delete(f"/api/v1/farms/{farm_a_id}", headers=headers_b)
    assert b_del_a_farm.status_code == 403

    b_prof = client.get("/api/v1/profile", headers=headers_b)
    assert b_prof.status_code == 200
    assert b_prof.json()["id"] == farmer_b_id
    assert b_prof.json()["full_name"] == "Lakshmi Devi"

    # 8. Logout
    logout_resp = client.post("/api/v1/auth/logout", headers=headers_a)
    assert logout_resp.status_code == 200
    assert logout_resp.json()["logged_out"] is True

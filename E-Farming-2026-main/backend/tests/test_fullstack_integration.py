import io
import time
import uuid
from datetime import date, timedelta
from types import SimpleNamespace

import httpx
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
from app.models import Base
from app.rag.llm import StructuredLLMOutput
from app.services.market_provider import market_cache
from app.services.weather_provider import weather_cache

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://fullstack-test.supabase.co"


def _make_token(user_id: str, email: str, exp_offset: int = 600) -> str:
    return jwt.encode(
        {
            "sub": user_id,
            "email": email,
            "role": "authenticated",
            "aud": "authenticated",
            "iss": f"{SUPABASE_URL}/auth/v1",
            "exp": int(time.time()) + exp_offset,
        },
        JWT_SECRET,
        algorithm="HS256",
    )


def _jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(34, 139, 34)).save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture()
def fullstack_env():
    weather_cache.clear()
    market_cache.clear()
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
        LLM_API_KEY="test-llm-key",
        LLM_MODEL="gemini-2.5-flash",
        MANDI_API_KEY="test-mandi-key",
    )
    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield TestingSession, settings
    finally:
        weather_cache.clear()
        market_cache.clear()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_cors_and_session_expiry_across_protected_endpoints(fullstack_env):
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        preflight = client.options(
            "/api/v1/farms",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Authorization,Content-Type",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers.get("access-control-allow-origin") == origin

    expired_token = _make_token(
        "11111111-1111-1111-1111-111111111111", "expired@karnataka.example", exp_offset=-60
    )
    expired_headers = {"Authorization": f"Bearer {expired_token}"}
    for path in (
        "/api/v1/auth/me",
        "/api/v1/profile",
        "/api/v1/farms",
        "/api/v1/crops",
        "/api/v1/crops/activities",
        "/api/v1/weather/current",
        "/api/v1/market/prices",
        "/api/v1/soil",
        "/api/v1/crop-doctor/records",
        "/api/v1/finance/expenses",
        "/api/v1/finance/income",
        "/api/v1/finance/analytics",
        "/api/v1/notifications",
        "/api/v1/assistant/conversations",
    ):
        assert client.get(path, headers=expired_headers).status_code == 401


def test_end_to_end_13_modules_and_cross_farmer_isolation(fullstack_env, monkeypatch):
    farmer_a_id = "11111111-1111-1111-1111-111111111111"
    farmer_b_id = "22222222-2222-2222-2222-222222222222"
    token_a = _make_token(farmer_a_id, "ramesh@mandya.example")
    token_b = _make_token(farmer_b_id, "sita@mysuru.example")

    class FakeSupabaseAuth:
        def sign_up(self, payload):
            return SimpleNamespace(
                user=SimpleNamespace(id=farmer_a_id, email=payload["email"]),
                session=SimpleNamespace(
                    access_token=token_a,
                    refresh_token="refresh-a",
                    expires_in=3600,
                    token_type="bearer",
                ),
            )

        def sign_in_with_password(self, payload):
            return SimpleNamespace(
                user=SimpleNamespace(id=farmer_a_id, email=payload["email"]),
                session=SimpleNamespace(
                    access_token=token_a,
                    refresh_token="refresh-a",
                    expires_in=3600,
                    token_type="bearer",
                ),
            )

    monkeypatch.setattr(
        "app.services.auth_service.get_supabase_anon_client",
        lambda _s: SimpleNamespace(auth=FakeSupabaseAuth()),
    )

    def _mock_httpx_get(url, params=None, headers=None, timeout=10.0, **_kwargs):
        today_ddmmyyyy = date.today().strftime("%d/%m/%Y")
        today_iso = date.today().isoformat()
        if "geocoding-api.open-meteo.com" in url:
            body = {
                "results": [
                    {
                        "name": "Mandya",
                        "admin1": "Karnataka",
                        "country": "India",
                        "country_code": "IN",
                        "latitude": 12.5218,
                        "longitude": 76.8951,
                        "timezone": "Asia/Kolkata",
                    }
                ]
            }
        elif "api.open-meteo.com" in url:
            body = {
                "current": {
                    "temperature_2m": 28.4,
                    "relative_humidity_2m": 64,
                    "apparent_temperature": 29.1,
                    "precipitation": 0.0,
                    "rain": 0.0,
                    "weather_code": 1,
                    "wind_speed_10m": 11.2,
                    "wind_direction_10m": 110,
                },
                "daily": {
                    "time": [today_iso, (date.today() + timedelta(days=1)).isoformat()],
                    "temperature_2m_min": [20.1, 19.8],
                    "temperature_2m_max": [30.4, 31.0],
                    "relative_humidity_2m_mean": [66, 68],
                    "precipitation_sum": [2.0, 26.5],
                    "precipitation_probability_max": [20, 80],
                    "wind_speed_10m_max": [14.0, 19.0],
                    "weather_code": [2, 63],
                },
            }
        elif "api.data.gov.in" in url:
            body = {
                "records": [
                    {
                        "state": "Karnataka",
                        "district": "Mandya",
                        "market": "Mandya APMC",
                        "commodity": "Paddy(Dhan)(Common)",
                        "variety": "Samba Mahsuri (BPT-5204)",
                        "grade": "FAQ",
                        "arrival_date": today_ddmmyyyy,
                        "min_price": "2250",
                        "max_price": "2540",
                        "modal_price": "2410",
                        "arrivals_in_tonnes": "95.0",
                    },
                    {
                        "state": "Karnataka",
                        "district": "Mysuru",
                        "market": "Mysuru APMC",
                        "commodity": "Paddy",
                        "variety": "Samba Mahsuri (BPT-5204)",
                        "grade": "FAQ",
                        "arrival_date": today_ddmmyyyy,
                        "min_price": "2300",
                        "max_price": "2600",
                        "modal_price": "2490",
                        "arrivals_in_tonnes": "80.0",
                    },
                ]
            }
        else:
            body = {}

        return httpx.Response(200, json=body, request=httpx.Request("GET", url))

    monkeypatch.setattr("app.services.weather_provider.httpx.get", _mock_httpx_get)
    monkeypatch.setattr("app.services.market_provider.httpx.get", _mock_httpx_get)
    monkeypatch.setattr(
        "app.services.auth_service.httpx.post",
        lambda url, **_kw: httpx.Response(200, request=httpx.Request("POST", url)),
    )
    monkeypatch.setattr(
        "app.services.assistant_service.generate_structured_rag_answer",
        lambda **_kw: StructuredLLMOutput(
            answer="Maintain field drainage for your Mandya paddy parcel.",
            recommendations=["Monitor stem borer traps weekly."],
        ),
    )

    # 1. Registration + 2. Login + Auth identity
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ramesh Gowda",
            "email": "ramesh@mandya.example",
            "phone": "+919845000010",
            "preferred_language": "en",
            "state": "Karnataka",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "ramesh@mandya.example", "password": "Password123!"},
    )
    assert login.status_code == 200
    headers_a = {"Authorization": f"Bearer {login.json()['access_token']}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}
    assert client.get("/api/v1/auth/me", headers=headers_a).status_code == 200

    # 3. Farmer Onboarding + Profile
    onboard = client.post(
        "/api/v1/profile/onboarding",
        headers=headers_a,
        json={
            "profile": {
                "full_name": "Ramesh Gowda",
                "phone": "+919845000010",
                "preferred_language": "en",
                "state": "Karnataka",
                "district": "Mandya",
                "taluk": "Mandya",
                "village": "Kirangoor",
                "farming_experience_years": 12,
                "farmer_category": "small",
            },
            "farm": {
                "name": "Cauvery Canal Plot",
                "land_area": 3.5,
                "area_unit": "acres",
                "location": "Kirangoor, Mandya",
                "district": "Mandya",
                "taluk": "Mandya",
                "village": "Kirangoor",
                "soil_type": "Red Loamy Soil",
                "irrigation_type": "canal",
                "latitude": 12.5218,
                "longitude": 76.8951,
            },
        },
    )
    assert onboard.status_code == 201
    assert onboard.json()["profile"]["onboarding_completed"] is True
    farm_id = onboard.json()["farm"]["id"]

    # 4. Farm Management
    farms_list = client.get("/api/v1/farms", headers=headers_a)
    assert farms_list.status_code == 200 and farms_list.json()["total"] == 1
    assert client.get(f"/api/v1/farms/{farm_id}", headers=headers_b).status_code == 403

    # 5. Crop Management & 6. Crop Planner
    assert client.get("/api/v1/crops/catalog").status_code == 200
    crop_res = client.post(
        "/api/v1/crops",
        headers=headers_a,
        json={
            "farm_id": farm_id,
            "crop_name": "Paddy",
            "variety": "BPT-5204 (Samba Mahsuri)",
            "season": "Kharif",
            "sowing_date": date.today().isoformat(),
            "planted_area_acres": 2.5,
            "growth_stage": "Active Tillering",
            "status": "active",
        },
    )
    assert crop_res.status_code == 201
    crop_id = crop_res.json()["id"]

    act_res = client.post(
        "/api/v1/crops/activities",
        headers=headers_a,
        json={
            "crop_id": crop_id,
            "activity_type": "irrigation",
            "title": "Check Canal Bund Drainage",
            "scheduled_date": (date.today() + timedelta(days=1)).isoformat(),
            "status": "scheduled",
        },
    )
    assert act_res.status_code == 201
    act_id = act_res.json()["id"]
    assert (
        client.put(
            f"/api/v1/crops/activities/{act_id}",
            headers=headers_b,
            json={
                "activity_type": "irrigation",
                "title": "Check Canal Bund Drainage",
                "scheduled_date": (date.today() + timedelta(days=1)).isoformat(),
                "status": "completed",
            },
        ).status_code
        == 403
    )

    # 7. Weather Intelligence
    cur_wx = client.get(f"/api/v1/weather/current?farm_id={farm_id}", headers=headers_a)
    assert cur_wx.status_code == 200 and cur_wx.json()["temperature_c"] == pytest.approx(28.4)
    fc_wx = client.get(f"/api/v1/weather/forecast?farm_id={farm_id}", headers=headers_a)
    assert fc_wx.status_code == 200 and len(fc_wx.json()["days"]) == 2

    # 8. Market Intelligence
    mkt_res = client.get("/api/v1/market/prices?commodity=Paddy", headers=headers_a)
    assert mkt_res.status_code == 200
    assert mkt_res.json()["data_mode"] == "live_official"
    cmp_res = client.post(
        "/api/v1/market/compare",
        headers=headers_a,
        json={
            "commodity": "Paddy",
            "quantity_quintals": 15,
            "entries": [
                {"mandi_name": "Mandya APMC", "distance_km": 6, "transport_cost_inr": 150},
                {"mandi_name": "Mysuru APMC", "distance_km": 48, "transport_cost_inr": 1200},
            ],
        },
    )
    assert cmp_res.status_code == 200 and len(cmp_res.json()["rows"]) == 2

    # 9. Soil Intelligence
    assert client.get("/api/v1/soil/reference").status_code == 200
    soil_res = client.post(
        "/api/v1/soil",
        headers=headers_a,
        json={
            "farm_id": farm_id,
            "sample_date": date.today().isoformat(),
            "ph_level": 6.4,
            "organic_carbon_pct": 0.58,
            "nitrogen_kg_ha": 290,
        },
    )
    assert soil_res.status_code == 201
    assert client.get(f"/api/v1/soil?farm_id={farm_id}", headers=headers_b).status_code == 403

    # 10. AI Crop Doctor (valid JPEG upload + invalid MIME upload check)
    assert client.get("/api/v1/crop-doctor/model-info").status_code == 200
    bad_upload = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=headers_a,
        data={"crop_name": "Tomato"},
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )
    assert bad_upload.status_code == 422

    good_upload = client.post(
        "/api/v1/crop-doctor/analyze",
        headers=headers_a,
        data={"crop_name": "Tomato", "farm_id": farm_id},
        files={"file": ("leaf.jpg", _jpeg_bytes(), "image/jpeg")},
    )
    assert good_upload.status_code == 201
    assert good_upload.json()["status"] == "model_not_trained"

    # 11. AI Assistant (RAG + Farm Memory + Citations)
    chat_res = client.post(
        "/api/v1/assistant/chat",
        headers=headers_a,
        json={"farm_id": farm_id, "message": "Paddy tillering stage guidance?", "language": "en"},
    )
    assert chat_res.status_code == 200
    assert len(chat_res.json()["message"]["sources"]) >= 1
    assert client.get("/api/v1/assistant/knowledge?crop=Paddy").status_code == 200

    # 12. Finance (Expenses, Income, Analytics)
    exp_res = client.post(
        "/api/v1/finance/expenses",
        headers=headers_a,
        json={
            "farm_id": farm_id,
            "crop_id": crop_id,
            "category": "seeds",
            "description": "BPT-5204 certified seed",
            "amount_inr": 3500,
            "expense_date": date.today().isoformat(),
            "payment_mode": "upi",
        },
    )
    assert exp_res.status_code == 201
    inc_res = client.post(
        "/api/v1/finance/income",
        headers=headers_a,
        json={
            "farm_id": farm_id,
            "crop_id": crop_id,
            "source_type": "crop_sale",
            "description": "Initial lot sale",
            "amount_inr": 15000,
            "buyer_or_mandi": "Mandya APMC",
            "income_date": date.today().isoformat(),
        },
    )
    assert inc_res.status_code == 201
    ana_res = client.get("/api/v1/finance/analytics", headers=headers_a)
    assert ana_res.status_code == 200
    assert float(ana_res.json()["net_profit_loss_inr"]) == pytest.approx(11500.0)

    # 13. Notifications (Activity + Weather cache alerts combined cleanly)
    notif_res = client.get("/api/v1/notifications", headers=headers_a)
    assert notif_res.status_code == 200
    assert notif_res.json()["unread_count"] >= 2

    # Logout
    logout_res = client.post("/api/v1/auth/logout", headers=headers_a)
    assert logout_res.status_code == 200

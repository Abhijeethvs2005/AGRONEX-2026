import time
import uuid
from datetime import date
from decimal import Decimal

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
from app.models import Base, Crop, Farm, UserProfile
from app.services.weather_provider import (
    OPEN_METEO_FORECAST_URL,
    OPEN_METEO_GEOCODING_URL,
    weather_cache,
)

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://weather-test.supabase.co"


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


def _sample_open_meteo_payload(rain_day1: float = 32.0, tmax_day2: float = 36.5):
    return {
        "latitude": 12.52,
        "longitude": 76.9,
        "timezone": "Asia/Kolkata",
        "current": {
            "time": "2026-12-04T15:30",
            "temperature_2m": 28.4,
            "relative_humidity_2m": 74,
            "apparent_temperature": 29.8,
            "precipitation": 1.2,
            "rain": 1.2,
            "weather_code": 80,
            "wind_speed_10m": 14.5,
            "wind_direction_10m": 120,
        },
        "daily": {
            "time": [
                "2026-12-04",
                "2026-12-05",
                "2026-12-06",
                "2026-12-07",
                "2026-12-08",
                "2026-12-09",
                "2026-12-10",
            ],
            "weather_code": [80, 65, 2, 1, 0, 2, 61],
            "temperature_2m_max": [29.0, 28.5, tmax_day2, 34.0, 33.5, 31.0, 29.5],
            "temperature_2m_min": [20.0, 19.5, 21.0, 20.5, 20.0, 19.8, 19.2],
            "precipitation_sum": [12.0, rain_day1, 0.0, 0.0, 0.0, 2.0, 15.0],
            "precipitation_probability_max": [70, 85, 10, 10, 5, 25, 65],
            "wind_speed_10m_max": [18.0, 26.0, 14.0, 12.0, 11.0, 15.0, 22.0],
            "relative_humidity_2m_mean": [78, 88, 60, 58, 55, 65, 75],
        },
    }


@pytest.fixture()
def weather_env():
    weather_cache.clear()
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
                UserProfile(
                    id=uuid.UUID(farmer_a_id),
                    full_name="Ramesh",
                    district="Mandya",
                ),
                UserProfile(
                    id=uuid.UUID(farmer_b_id),
                    full_name="No Location Farmer",
                    district=None,
                ),
            ]
        )
        db.flush()
        farm_a = Farm(
            user_id=uuid.UUID(farmer_a_id),
            name="Cauvery Arecanut & Paddy Farm",
            district="Mandya",
            taluk="Mandya",
            land_area=Decimal("3.0"),
            area_unit="acres",
            area_acres=Decimal("3.0"),
            irrigation_type="canal",
            latitude=Decimal("12.5218"),
            longitude=Decimal("76.8951"),
        )
        db.add(farm_a)
        db.flush()
        db.add(
            Crop(
                user_id=uuid.UUID(farmer_a_id),
                farm_id=farm_a.id,
                crop_name="Arecanut",
                variety="Mangala",
                season="Perennial",
                sowing_date=date(2025, 6, 15),
                planted_area_acres=Decimal("2.0"),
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

    settings = Settings(
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        WEATHER_CACHE_TTL_SECONDS=900,
    )
    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield {
            "farm_a_id": farm_a_id,
            "headers_a": {"Authorization": f"Bearer {_make_token(farmer_a_id, 'ramesh@karnataka.example')}"},
            "headers_b": {"Authorization": f"Bearer {_make_token(farmer_b_id, 'noloc@karnataka.example')}"},
        }
    finally:
        weather_cache.clear()
        app.dependency_overrides.clear()
        engine.dispose()


def test_valid_locations_forecast_alerts_actions_and_cache_refresh(weather_env, monkeypatch) -> None:
    """Test valid farm/district weather, alerts, Weather-to-Action engine, caching, and refresh."""
    calls = {"forecast": 0, "geo": 0}
    forecast_rain = {"val": 32.0}

    class MockResp:
        def __init__(self, data):
            self._data = data

        def raise_for_status(self):
            return None

        def json(self):
            return self._data

    def fake_get(url, params=None, timeout=10.0):
        if url == OPEN_METEO_GEOCODING_URL:
            calls["geo"] += 1
            return MockResp(
                {
                    "results": [
                        {
                            "name": "Shivamogga",
                            "admin1": "Karnataka",
                            "country": "India",
                            "country_code": "IN",
                            "latitude": 13.9299,
                            "longitude": 75.5681,
                            "timezone": "Asia/Kolkata",
                        }
                    ]
                }
            )
        if url == OPEN_METEO_FORECAST_URL:
            calls["forecast"] += 1
            return MockResp(_sample_open_meteo_payload(rain_day1=forecast_rain["val"]))
        raise AssertionError(f"Unexpected URL {url}")

    monkeypatch.setattr(httpx, "get", fake_get)

    # 1. Valid farm_id weather (current + 7-day forecast + Weather-to-Action)
    cur = client.get(
        f"/api/v1/weather/current?farm_id={weather_env['farm_a_id']}",
        headers=weather_env["headers_a"],
    )
    assert cur.status_code == 200
    cur_body = cur.json()
    assert cur_body["data_type"] == "observation_or_nowcast"
    assert "Open-Meteo" in cur_body["provider"]
    assert cur_body["temperature_c"] == 28.4
    assert cur_body["humidity_pct"] == 74.0
    assert cur_body["cached"] is False

    # 2. Forecast hits cache on first forecast call (same coords)
    fc1 = client.get(
        f"/api/v1/weather/forecast?farm_id={weather_env['farm_a_id']}",
        headers=weather_env["headers_a"],
    )
    assert fc1.status_code == 200
    fc1_body = fc1.json()
    assert fc1_body["data_type"] == "forecast"
    assert fc1_body["cached"] is True
    assert len(fc1_body["days"]) == 7
    assert any(a["code"] == "moderate_heavy_rainfall" for a in fc1_body["alerts"])
    categories = {act["category"] for act in fc1_body["farming_actions"]}
    assert {"irrigation", "drainage", "heat_management"}.issubset(categories)
    assert "probabilistic" in fc1_body["uncertainty_notice"].lower()

    # 3. Refresh=true bypasses cache and pulls updated forecast
    forecast_rain["val"] = 58.0
    fc_refresh = client.get(
        f"/api/v1/weather/forecast?farm_id={weather_env['farm_a_id']}&refresh=true",
        headers=weather_env["headers_a"],
    )
    assert fc_refresh.status_code == 200
    assert fc_refresh.json()["cached"] is False
    assert fc_refresh.json()["days"][1]["precipitation_mm"] == 58.0
    assert any(a["code"] == "heavy_rainfall_severe" for a in fc_refresh.json()["alerts"])
    assert calls["forecast"] == 2

    # 4. District geocoding works
    dist_cur = client.get(
        "/api/v1/weather/current?district=Shivamogga",
        headers=weather_env["headers_a"],
    )
    assert dist_cur.status_code == 200
    assert "Shivamogga" in dist_cur.json()["location"]["label"]
    assert calls["geo"] == 1

    # 5. Cross-farmer farm_id returns 403
    forbidden = client.get(
        f"/api/v1/weather/current?farm_id={weather_env['farm_a_id']}",
        headers=weather_env["headers_b"],
    )
    assert forbidden.status_code == 403


def test_invalid_locations_and_validation_errors(weather_env, monkeypatch) -> None:
    """Test invalid location 404 and incomplete parameter 422."""
    class EmptyGeoResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"results": []}

    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: EmptyGeoResp())

    not_found = client.get(
        "/api/v1/weather/current?location=NonexistentVillageXYZ",
        headers=weather_env["headers_a"],
    )
    assert not_found.status_code == 404

    partial_coords = client.get(
        "/api/v1/weather/current?lat=12.5",
        headers=weather_env["headers_a"],
    )
    assert partial_coords.status_code == 422

    no_loc = client.get("/api/v1/weather/forecast", headers=weather_env["headers_b"])
    assert no_loc.status_code == 422


def test_missing_api_data_and_provider_errors(weather_env, monkeypatch) -> None:
    """Test incomplete provider payloads and HTTP failures return 503 without fabricating data."""
    class IncompleteResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"latitude": 12.52, "longitude": 76.9}

    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: IncompleteResp())
    r_missing = client.get(
        "/api/v1/weather/current?lat=12.52&lon=76.90",
        headers=weather_env["headers_a"],
    )
    assert r_missing.status_code == 503
    assert r_missing.json()["error"]["code"] == "weather_incomplete_data"

    def raise_http_error(*args, **kwargs):
        raise httpx.ConnectError("upstream timeout")

    monkeypatch.setattr(httpx, "get", raise_http_error)
    r_err = client.get(
        "/api/v1/weather/forecast?lat=12.52&lon=76.90",
        headers=weather_env["headers_a"],
    )
    assert r_err.status_code == 503
    assert r_err.json()["error"]["code"] == "weather_provider_unavailable"

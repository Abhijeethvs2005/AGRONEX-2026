import time
from datetime import date, timedelta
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
from app.models import Base, MarketPriceRecord
from app.services.market_provider import market_cache

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://market-test.supabase.co"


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


@pytest.fixture()
def market_env():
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

    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
    )
    try:
        yield {
            "Session": TestingSession,
            "headers": {"Authorization": f"Bearer {_make_token('11111111-1111-1111-1111-111111111111')}"},
        }
    finally:
        market_cache.clear()
        app.dependency_overrides.clear()
        engine.dispose()


def test_unavailable_official_data_does_not_fabricate_prices(market_env) -> None:
    """When MANDI_API_KEY is unset and DB is empty, /market/prices returns unavailable unless allow_demo=true."""
    resp = client.get("/api/v1/market/prices?commodity=Arecanut", headers=market_env["headers"])
    assert resp.status_code == 200
    body = resp.json()
    assert body["data_mode"] == "unavailable"
    assert body["is_demo_data"] is False
    assert body["items"] == []

    # Explicit demonstration mode is clearly labelled
    demo_resp = client.get(
        "/api/v1/market/prices?commodity=Arecanut&allow_demo=true",
        headers=market_env["headers"],
    )
    assert demo_resp.status_code == 200
    demo_body = demo_resp.json()
    assert demo_body["data_mode"] == "demonstration"
    assert demo_body["is_demo_data"] is True
    assert len(demo_body["items"]) >= 1
    assert all(item["is_demo_data"] is True for item in demo_body["items"])


def test_real_data_gov_agmarknet_response_and_caching(market_env, monkeypatch) -> None:
    """Test parsing live data.gov.in Agmarknet records, caching, and upstream 503 failure."""
    app.dependency_overrides[get_settings] = lambda: Settings(
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        MANDI_API_KEY="test-data-gov-api-key",
    )

    calls = {"count": 0}
    today_ddmmyyyy = date.today().strftime("%d/%m/%Y")

    class MockGovResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "records": [
                    {
                        "state": "Karnataka",
                        "district": "Shivamogga",
                        "market": "Shivamogga APMC",
                        "commodity": "Arecanut",
                        "variety": "Rashi",
                        "grade": "FAQ",
                        "arrival_date": today_ddmmyyyy,
                        "min_price": "39000",
                        "max_price": "46500",
                        "modal_price": "43200",
                    },
                    {
                        "state": "Karnataka",
                        "district": "Uttara Kannada",
                        "market": "Sirsi APMC",
                        "commodity": "Arecanut",
                        "variety": "Chali",
                        "grade": "FAQ",
                        "arrival_date": today_ddmmyyyy,
                        "min_price": "35000",
                        "max_price": "40200",
                        "modal_price": "38100",
                    },
                ]
            }

    def fake_get(*args, **kwargs):
        calls["count"] += 1
        return MockGovResp()

    monkeypatch.setattr(httpx, "get", fake_get)

    r1 = client.get(
        "/api/v1/market/prices?state=Karnataka&commodity=Arecanut",
        headers=market_env["headers"],
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["data_mode"] == "live_official"
    assert b1["is_demo_data"] is False
    assert b1["cached"] is False
    assert len(b1["items"]) == 2
    assert b1["items"][0]["arrival_tonnes"] is None
    assert float(b1["items"][0]["modal_price_inr"]) == 43200.0

    # Second call uses TTL cache
    r2 = client.get(
        "/api/v1/market/prices?state=Karnataka&commodity=Arecanut",
        headers=market_env["headers"],
    )
    assert r2.status_code == 200
    assert r2.json()["cached"] is True
    assert calls["count"] == 1

    # Upstream failure with refresh=true returns 503 without fabricating prices
    def fail_get(*args, **kwargs):
        raise httpx.ConnectError("data.gov.in unreachable")

    monkeypatch.setattr(httpx, "get", fail_get)
    r_err = client.get(
        "/api/v1/market/prices?state=Karnataka&commodity=Arecanut&refresh=true",
        headers=market_env["headers"],
    )
    assert r_err.status_code == 503
    assert r_err.json()["error"]["code"] == "market_provider_unavailable"


def test_historical_prices_never_labeled_live_and_smart_comparator(market_env) -> None:
    """Verify stored historical records stay marked historical and comparator factors transport into net return."""
    Session = market_env["Session"]
    past_day = date.today() - timedelta(days=5)
    older_day = date.today() - timedelta(days=12)

    with Session() as db:
        db.add_all(
            [
                MarketPriceRecord(
                    state="Karnataka",
                    district="Shivamogga",
                    mandi_name="Shivamogga APMC",
                    commodity="Arecanut",
                    variety="Rashi",
                    min_price_inr=Decimal("39000.00"),
                    max_price_inr=Decimal("44000.00"),
                    modal_price_inr=Decimal("42000.00"),
                    price_date=past_day,
                    source="Agmarknet Archive",
                ),
                MarketPriceRecord(
                    state="Karnataka",
                    district="Uttara Kannada",
                    mandi_name="Sirsi APMC",
                    commodity="Arecanut",
                    variety="Rashi",
                    min_price_inr=Decimal("38500.00"),
                    max_price_inr=Decimal("43200.00"),
                    modal_price_inr=Decimal("41500.00"),
                    price_date=past_day,
                    source="Agmarknet Archive",
                ),
                MarketPriceRecord(
                    state="Karnataka",
                    district="Shivamogga",
                    mandi_name="Shivamogga APMC",
                    commodity="Arecanut",
                    variety="Rashi",
                    min_price_inr=Decimal("38000.00"),
                    max_price_inr=Decimal("43000.00"),
                    modal_price_inr=Decimal("41000.00"),
                    price_date=older_day,
                    source="Agmarknet Archive",
                ),
            ]
        )
        db.commit()

    # Stored DB records must be reported as stored_historical, not live
    prices = client.get("/api/v1/market/prices?commodity=Arecanut", headers=market_env["headers"])
    assert prices.status_code == 200
    assert prices.json()["data_mode"] == "stored_historical"
    assert all(item["is_historical"] is True for item in prices.json()["items"])

    hist = client.get("/api/v1/market/history?commodity=Arecanut&days=30", headers=market_env["headers"])
    assert hist.status_code == 200
    assert hist.json()["is_historical"] is True
    assert len(hist.json()["series"]) == 3

    # Smart Comparator: 2 quintals -> Shivamogga has higher modal price (42000 vs 41500),
    # but Sirsi has much lower transport cost (1000 vs 4000), yielding higher net return!
    comp = client.post(
        "/api/v1/market/compare",
        headers=market_env["headers"],
        json={
            "commodity": "Arecanut",
            "quantity_quintals": 2,
            "entries": [
                {
                    "mandi_name": "Shivamogga APMC",
                    "distance_km": 140,
                    "transport_cost_inr": 4000,
                },
                {
                    "mandi_name": "Sirsi APMC",
                    "distance_km": 35,
                    "transport_cost_inr": 1000,
                },
                {
                    "mandi_name": "Unavailable Mandi XYZ",
                    "distance_km": 50,
                },
            ],
        },
    )
    assert comp.status_code == 200
    comp_body = comp.json()
    # Sirsi net = 83000 - 1000 = 82000; Shivamogga net = 84000 - 4000 = 80000
    assert comp_body["rows"][0]["mandi_name"] == "Sirsi APMC"
    assert float(comp_body["rows"][0]["estimated_net_return_inr"]) == 82000.0
    assert comp_body["rows"][1]["mandi_name"] == "Shivamogga APMC"
    assert float(comp_body["rows"][1]["estimated_net_return_inr"]) == 80000.0
    assert comp_body["rows"][2]["price_available"] is False
    assert "does NOT recommend a market based solely on highest modal price" in comp_body["comparison_guidance"]


def test_agmarknet_filters_retries_errors_and_no_secret_leak(market_env, monkeypatch, caplog) -> None:
    """Verify state.keyword filter, User-Agent header, transient retry, error handling, and secret safety."""
    secret_key = "super-secret-mandi-key-do-not-leak"
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        MANDI_API_KEY=secret_key,
    )
    monkeypatch.setattr("app.services.market_provider.time.sleep", lambda _s: None)

    today_ddmmyyyy = date.today().strftime("%d/%m/%Y")
    captured = []
    attempts = {"count": 0}

    def retry_then_succeed(url, params=None, headers=None, timeout=None):
        attempts["count"] += 1
        captured.append({"params": params, "headers": headers})
        if attempts["count"] == 1:
            raise httpx.ReadTimeout("transient read timeout")
        req = httpx.Request("GET", url, params=params)
        return httpx.Response(
            200,
            json={
                "records": [
                    {
                        "state": "Karnataka",
                        "district": "Bellary",
                        "market": "Kampli APMC",
                        "commodity": "Rice",
                        "variety": "Medium",
                        "grade": "Local",
                        "arrival_date": today_ddmmyyyy,
                        "min_price": 5300,
                        "max_price": 5650,
                        "modal_price": 5475,
                    }
                ]
            },
            request=req,
        )

    monkeypatch.setattr(httpx, "get", retry_then_succeed)
    r_ok = client.get("/api/v1/market/prices?state=karnataka&limit=5", headers=market_env["headers"])
    assert r_ok.status_code == 200
    assert attempts["count"] == 2
    assert captured[0]["params"]["filters[state.keyword]"] == "Karnataka"
    assert captured[0]["headers"]["User-Agent"] == "AGRONEX-Backend/1.0"
    assert r_ok.json()["data_mode"] == "live_official"
    assert len(r_ok.json()["items"]) == 1

    # Persistent timeout -> 503 without leaking MANDI_API_KEY in logs or body
    caplog.clear()
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: (_ for _ in ()).throw(httpx.ReadTimeout(f"timeout on api-key={secret_key}")),
    )
    r_timeout = client.get(
        "/api/v1/market/prices?state=Karnataka&limit=5&refresh=true",
        headers=market_env["headers"],
    )
    assert r_timeout.status_code == 503
    assert r_timeout.json()["error"]["code"] == "market_provider_unavailable"
    assert secret_key not in r_timeout.text
    assert secret_key not in caplog.text

    # 403 invalid key -> market_integration_unavailable
    req_403 = httpx.Request("GET", "https://api.data.gov.in/resource/test")
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: httpx.Response(403, json={"error": "Forbidden"}, request=req_403),
    )
    r_403 = client.get(
        "/api/v1/market/prices?state=Karnataka&refresh=true",
        headers=market_env["headers"],
    )
    assert r_403.status_code == 503
    assert r_403.json()["error"]["code"] == "market_integration_unavailable"

    # Invalid JSON -> market_invalid_response
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: httpx.Response(200, content=b"not-json", request=req_403),
    )
    r_bad_json = client.get(
        "/api/v1/market/prices?state=Karnataka&refresh=true",
        headers=market_env["headers"],
    )
    assert r_bad_json.status_code == 503
    assert r_bad_json.json()["error"]["code"] == "market_invalid_response"

    # Empty records list -> 200 live_official with items=[]
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: httpx.Response(200, json={"records": []}, request=req_403),
    )
    r_empty = client.get(
        "/api/v1/market/prices?state=Karnataka&refresh=true",
        headers=market_env["headers"],
    )
    assert r_empty.status_code == 200
    assert r_empty.json()["data_mode"] == "live_official"
    assert r_empty.json()["is_demo_data"] is False
    assert r_empty.json()["items"] == []

    # Even with allow_demo=true, official API 0-results never falls back to demo data
    r_empty_demo_flag = client.get(
        "/api/v1/market/prices?state=Karnataka&allow_demo=true",
        headers=market_env["headers"],
    )
    assert r_empty_demo_flag.status_code == 200
    assert r_empty_demo_flag.json()["data_mode"] == "live_official"
    assert r_empty_demo_flag.json()["is_demo_data"] is False
    assert r_empty_demo_flag.json()["items"] == []


def test_agmarknet_state_aliases_and_broadened_district_commodity_matching(market_env, monkeypatch) -> None:
    """Verify Kerala->Keralam/case normalization and broadened local alias matching for district & commodity."""
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        MANDI_API_KEY="test-alias-key",
    )
    today_ddmmyyyy = date.today().strftime("%d/%m/%Y")
    captured_params = []

    def mock_gov_get(url, params=None, headers=None, timeout=None):
        captured_params.append(dict(params or {}))
        req = httpx.Request("GET", url, params=params)
        # Strict subfilters return 0 (simulating Bellary vs Ballari / Cashewnuts vs Cashew mismatch)
        if "filters[district]" in (params or {}) or "filters[commodity]" in (params or {}):
            return httpx.Response(200, json={"total": 0, "records": []}, request=req)

        state_kw = (params or {}).get("filters[state.keyword]")
        if state_kw == "Keralam":
            recs = [
                {
                    "state": "Keralam",
                    "district": "Palakad",
                    "market": "Palakkad APMC",
                    "commodity": "Cashewnuts",
                    "variety": "Local",
                    "grade": "FAQ",
                    "arrival_date": today_ddmmyyyy,
                    "min_price": 10200,
                    "max_price": 12400,
                    "modal_price": 11500,
                }
            ]
        else:
            recs = [
                {
                    "state": "Karnataka",
                    "district": "Bellary",
                    "market": "Kampli APMC",
                    "commodity": "Cashewnuts",
                    "variety": "Local",
                    "grade": "FAQ",
                    "arrival_date": today_ddmmyyyy,
                    "min_price": 10000,
                    "max_price": 12000,
                    "modal_price": 11000,
                },
                {
                    "state": "Karnataka",
                    "district": "Mandya",
                    "market": "Mandya APMC",
                    "commodity": "Paddy(Common)",
                    "variety": "Common",
                    "grade": "FAQ",
                    "arrival_date": today_ddmmyyyy,
                    "min_price": 2200,
                    "max_price": 2400,
                    "modal_price": 2300,
                },
            ]
        return httpx.Response(200, json={"total": len(recs), "records": recs}, request=req)

    monkeypatch.setattr(httpx, "get", mock_gov_get)

    # 1. Uppercase KARNATAKA + modern district "Ballari" + canonical "Cashew" resolves to Bellary + Cashew
    r_ka = client.get(
        "/api/v1/market/prices?state=KARNATAKA&district=Ballari&commodity=Cashew",
        headers=market_env["headers"],
    )
    assert r_ka.status_code == 200
    body_ka = r_ka.json()
    assert body_ka["data_mode"] == "live_official"
    assert body_ka["cached"] is False
    assert "Newly fetched official" in body_ka["notice"]
    assert len(body_ka["items"]) == 1
    assert body_ka["items"][0]["district"] == "Bellary"
    assert body_ka["items"][0]["commodity"] == "Cashew"
    assert captured_params[0]["filters[state.keyword]"] == "Karnataka"

    # 2. Cached call reports cached notice clearly
    r_ka_cached = client.get(
        "/api/v1/market/prices?state=KARNATAKA&district=Ballari&commodity=Cashew",
        headers=market_env["headers"],
    )
    assert r_ka_cached.status_code == 200
    assert r_ka_cached.json()["cached"] is True
    assert "Cached official" in r_ka_cached.json()["notice"]

    # 3. Kerala -> Keralam + Palakkad -> Palakad alias
    r_kl = client.get(
        "/api/v1/market/prices?state=Kerala&district=Palakkad",
        headers=market_env["headers"],
    )
    assert r_kl.status_code == 200
    assert len(r_kl.json()["items"]) == 1
    assert r_kl.json()["items"][0]["state"] == "Keralam"
    assert any(p.get("filters[state.keyword]") == "Keralam" for p in captured_params)

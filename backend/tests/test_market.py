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

import time
import uuid
from datetime import date, datetime, timedelta, timezone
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
from app.models import (
    Base,
    Crop,
    CropActivity,
    Farm,
    MarketPriceRecord,
    Notification,
    UserProfile,
)
from app.services.weather_provider import weather_cache

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://finance-notif-test.supabase.co"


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
def finance_env():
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
                    full_name="Farmer A",
                    onboarding_completed=False,
                ),
                UserProfile(
                    id=uuid.UUID(farmer_b_id),
                    full_name="Farmer B",
                    onboarding_completed=True,
                ),
            ]
        )
        db.flush()

        farm_a1 = Farm(
            user_id=uuid.UUID(farmer_a_id),
            name="Shimoga Areca Estate",
            district="Shivamogga",
            taluk="Thirthahalli",
            land_area=Decimal("3.0"),
            area_unit="acres",
            area_acres=Decimal("3.0"),
            irrigation_type="drip",
            latitude=Decimal("13.6900"),
            longitude=Decimal("75.2400"),
        )
        farm_a2 = Farm(
            user_id=uuid.UUID(farmer_a_id),
            name="Mandya Paddy Plot",
            district="Mandya",
            taluk="Mandya",
            land_area=Decimal("2.0"),
            area_unit="acres",
            area_acres=Decimal("2.0"),
            irrigation_type="canal",
        )
        farm_b = Farm(
            user_id=uuid.UUID(farmer_b_id),
            name="Farmer B Plot",
            district="Mysuru",
            taluk="Nanjangud",
            land_area=Decimal("4.0"),
            area_unit="acres",
            area_acres=Decimal("4.0"),
            irrigation_type="borewell",
        )
        db.add_all([farm_a1, farm_a2, farm_b])
        db.flush()

        crop_areca = Crop(
            user_id=uuid.UUID(farmer_a_id),
            farm_id=farm_a1.id,
            crop_name="Arecanut",
            variety="Mangala",
            season="Perennial",
            sowing_date=date(2024, 6, 15),
            planted_area_acres=Decimal("2.5"),
            expected_yield_quintals=Decimal("50.00"),
            status="active",
        )
        crop_paddy = Crop(
            user_id=uuid.UUID(farmer_a_id),
            farm_id=farm_a2.id,
            crop_name="Paddy",
            variety="Jaya",
            season="Kharif",
            sowing_date=date(2026, 7, 1),
            planted_area_acres=Decimal("2.0"),
            status="active",
        )
        db.add_all([crop_areca, crop_paddy])
        db.flush()

        db.commit()
        ids = {
            "farmer_a": farmer_a_id,
            "farmer_b": farmer_b_id,
            "farm_a1": str(farm_a1.id),
            "farm_a2": str(farm_a2.id),
            "farm_b": str(farm_b.id),
            "crop_areca": str(crop_areca.id),
            "crop_paddy": str(crop_paddy.id),
        }

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    def override_get_settings():
        return Settings(
            SUPABASE_URL=SUPABASE_URL,
            SUPABASE_JWT_SECRET=JWT_SECRET,
            SUPABASE_JWT_AUDIENCE="authenticated",
            DATABASE_URL="sqlite+pysqlite:///:memory:",
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    try:
        yield ids, TestingSession
    finally:
        weather_cache.clear()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_expense_and_income_crud_and_date_filters(finance_env):
    ids, _ = finance_env
    headers = {"Authorization": f"Bearer {_make_token(ids['farmer_a'])}"}

    # Validation rejects non-positive amount
    bad = client.post(
        "/api/v1/finance/expenses",
        headers=headers,
        json={
            "farm_id": ids["farm_a1"],
            "category": "seeds",
            "description": "Invalid zero expense",
            "amount_inr": 0,
            "expense_date": "2026-10-15",
        },
    )
    assert bad.status_code == 422

    # Create categorized expenses across dates, farms, and crops
    e1 = client.post(
        "/api/v1/finance/expenses",
        headers=headers,
        json={
            "farm_id": ids["farm_a1"],
            "crop_id": ids["crop_areca"],
            "category": "fertilizer",
            "description": "Potash & Bordeaux mix",
            "amount_inr": 6500.50,
            "expense_date": "2026-10-12",
            "payment_mode": "upi",
        },
    )
    assert e1.status_code == 201
    e1_id = e1.json()["id"]
    assert e1.json()["farm_name"] == "Shimoga Areca Estate"
    assert e1.json()["crop_name"] == "Arecanut"

    e2 = client.post(
        "/api/v1/finance/expenses",
        headers=headers,
        json={
            "farm_id": ids["farm_a2"],
            "crop_id": ids["crop_paddy"],
            "category": "labor",
            "description": "Transplanting labor",
            "amount_inr": 4000,
            "expense_date": "2026-11-05",
            "payment_mode": "cash",
        },
    )
    assert e2.status_code == 201
    e2_id = e2.json()["id"]

    # Date filter only catches November expense
    nov_only = client.get(
        "/api/v1/finance/expenses?from_date=2026-11-01&to_date=2026-11-30",
        headers=headers,
    )
    assert nov_only.status_code == 200
    assert nov_only.json()["total"] == 1
    assert float(nov_only.json()["total_amount_inr"]) == pytest.approx(4000.0)

    # Update e1 amount
    upd = client.put(
        f"/api/v1/finance/expenses/{e1_id}",
        headers=headers,
        json={
            "farm_id": ids["farm_a1"],
            "crop_id": ids["crop_areca"],
            "category": "fertilizer",
            "description": "Potash & Bordeaux mix updated",
            "amount_inr": 7000,
            "expense_date": "2026-10-12",
            "payment_mode": "upi",
        },
    )
    assert upd.status_code == 200
    assert float(upd.json()["amount_inr"]) == pytest.approx(7000.0)

    # Create income records
    inc1 = client.post(
        "/api/v1/finance/income",
        headers=headers,
        json={
            "farm_id": ids["farm_a2"],
            "crop_id": ids["crop_paddy"],
            "source_type": "crop_sale",
            "description": "Paddy Lot 1 Sale",
            "quantity_quintals": 10.0,
            "price_per_quintal_inr": 2300.0,
            "amount_inr": 23000.0,
            "buyer_or_mandi": "Mandya APMC",
            "income_date": "2026-11-20",
        },
    )
    assert inc1.status_code == 201
    inc1_id = inc1.json()["id"]
    assert inc1.json()["buyer_or_mandi"] == "Mandya APMC"

    # Update & delete checks
    inc_upd = client.put(
        f"/api/v1/finance/income/{inc1_id}",
        headers=headers,
        json={
            "farm_id": ids["farm_a2"],
            "crop_id": ids["crop_paddy"],
            "source_type": "crop_sale",
            "description": "Paddy Lot 1 Revised",
            "quantity_quintals": 10.0,
            "price_per_quintal_inr": 2400.0,
            "amount_inr": 24000.0,
            "buyer_or_mandi": "Mandya APMC",
            "income_date": "2026-11-20",
        },
    )
    assert inc_upd.status_code == 200
    assert float(inc_upd.json()["amount_inr"]) == pytest.approx(24000.0)

    del_exp = client.delete(f"/api/v1/finance/expenses/{e2_id}", headers=headers)
    assert del_exp.status_code == 204
    after_del = client.get("/api/v1/finance/expenses", headers=headers)
    assert after_del.json()["total"] == 1


def test_finance_analytics_actual_only_breakdowns_and_trends(finance_env):
    ids, _ = finance_env
    headers = {"Authorization": f"Bearer {_make_token(ids['farmer_a'])}"}

    # Even though crop_areca has expected_yield_quintals=50.00, no income is recorded for it yet.
    client.post(
        "/api/v1/finance/expenses",
        headers=headers,
        json={
            "farm_id": ids["farm_a1"],
            "crop_id": ids["crop_areca"],
            "category": "fertilizer",
            "description": "Areca nutrition",
            "amount_inr": 10000,
            "expense_date": "2026-10-10",
            "payment_mode": "upi",
        },
    )
    client.post(
        "/api/v1/finance/expenses",
        headers=headers,
        json={
            "farm_id": ids["farm_a2"],
            "crop_id": ids["crop_paddy"],
            "category": "seeds",
            "description": "Paddy certified seeds",
            "amount_inr": 5000,
            "expense_date": "2026-11-02",
            "payment_mode": "cash",
        },
    )
    client.post(
        "/api/v1/finance/income",
        headers=headers,
        json={
            "farm_id": ids["farm_a2"],
            "crop_id": ids["crop_paddy"],
            "source_type": "crop_sale",
            "description": "Paddy harvest sale",
            "amount_inr": 20000,
            "buyer_or_mandi": "Mandya APMC",
            "income_date": "2026-11-25",
        },
    )

    res = client.get("/api/v1/finance/analytics", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["currency"] == "INR"
    assert float(body["total_expenses_inr"]) == pytest.approx(15000.0)
    # Must NOT invent estimated income from crop_areca's expected_yield_quintals
    assert float(body["total_income_inr"]) == pytest.approx(20000.0)
    assert float(body["net_profit_loss_inr"]) == pytest.approx(5000.0)
    assert body["profit_status"] == "profit"
    assert "never counted as actual income" in body["transparency_note"].lower()

    cat_map = {item["key"]: item for item in body["expenses_by_category"]}
    assert float(cat_map["fertilizer"]["amount_inr"]) == pytest.approx(10000.0)
    assert float(cat_map["seeds"]["amount_inr"]) == pytest.approx(5000.0)

    crop_map = {item["label"]: item for item in body["crop_wise_expenses"]}
    assert float(crop_map["Arecanut"]["amount_inr"]) == pytest.approx(10000.0)
    assert float(crop_map["Paddy"]["amount_inr"]) == pytest.approx(5000.0)

    farm_map = {item["label"]: item for item in body["farm_wise_expenses"]}
    assert float(farm_map["Shimoga Areca Estate"]["amount_inr"]) == pytest.approx(10000.0)
    assert float(farm_map["Mandya Paddy Plot"]["amount_inr"]) == pytest.approx(5000.0)

    months = {m["month"]: m for m in body["monthly_trends"]}
    assert float(months["2026-10"]["expenses_inr"]) == pytest.approx(10000.0)
    assert float(months["2026-10"]["income_inr"]) == pytest.approx(0.0)
    assert float(months["2026-10"]["net_inr"]) == pytest.approx(-10000.0)
    assert float(months["2026-11"]["expenses_inr"]) == pytest.approx(5000.0)
    assert float(months["2026-11"]["income_inr"]) == pytest.approx(20000.0)
    assert float(months["2026-11"]["net_inr"]) == pytest.approx(15000.0)

    # Filter to farm_a1 only -> net loss without any fabricated income
    res_loss = client.get(
        f"/api/v1/finance/analytics?farm_id={ids['farm_a1']}",
        headers=headers,
    )
    assert res_loss.status_code == 200
    assert float(res_loss.json()["total_income_inr"]) == pytest.approx(0.0)
    assert float(res_loss.json()["net_profit_loss_inr"]) == pytest.approx(-10000.0)
    assert res_loss.json()["profit_status"] == "loss"


def test_cross_farmer_finance_and_notification_ownership_blocked(finance_env):
    ids, TestingSession = finance_env
    headers_a = {"Authorization": f"Bearer {_make_token(ids['farmer_a'])}"}
    headers_b = {"Authorization": f"Bearer {_make_token(ids['farmer_b'])}"}

    # Unauthenticated blocked
    assert client.get("/api/v1/finance/expenses").status_code == 401
    assert client.get("/api/v1/notifications").status_code == 401

    exp_a = client.post(
        "/api/v1/finance/expenses",
        headers=headers_a,
        json={
            "farm_id": ids["farm_a1"],
            "category": "machinery",
            "description": "Sprayer rental",
            "amount_inr": 1500,
            "expense_date": "2026-11-12",
        },
    ).json()

    inc_a = client.post(
        "/api/v1/finance/income",
        headers=headers_a,
        json={
            "farm_id": ids["farm_a1"],
            "source_type": "crop_sale",
            "description": "Arecanut batch",
            "amount_inr": 18000,
            "income_date": "2026-11-18",
        },
    ).json()

    # Farmer B cannot attach Farmer A's farm_id or edit/delete Farmer A's records
    assert (
        client.post(
            "/api/v1/finance/expenses",
            headers=headers_b,
            json={
                "farm_id": ids["farm_a1"],
                "category": "seeds",
                "description": "Hijack attempt",
                "amount_inr": 500,
                "expense_date": "2026-11-12",
            },
        ).status_code
        == 403
    )
    assert (
        client.put(
            f"/api/v1/finance/expenses/{exp_a['id']}",
            headers=headers_b,
            json={
                "category": "seeds",
                "description": "Hijack",
                "amount_inr": 100,
                "expense_date": "2026-11-12",
            },
        ).status_code
        == 403
    )
    assert client.delete(f"/api/v1/finance/expenses/{exp_a['id']}", headers=headers_b).status_code == 403
    assert client.delete(f"/api/v1/finance/income/{inc_a['id']}", headers=headers_b).status_code == 403
    assert client.get(f"/api/v1/finance/analytics?farm_id={ids['farm_a1']}", headers=headers_b).status_code == 403

    # Farmer B cannot mark Farmer A's persisted notification as read
    with TestingSession() as db:
        notif_a = Notification(
            user_id=uuid.UUID(ids["farmer_a"]),
            farm_id=uuid.UUID(ids["farm_a1"]),
            category="scheme",
            severity="info",
            title="PM-KISAN KYC Reminder",
            message="Complete e-KYC before seasonal installment cutoff.",
        )
        db.add(notif_a)
        db.commit()
        notif_a_id = str(notif_a.id)

    assert client.patch(f"/api/v1/notifications/{notif_a_id}/read", headers=headers_b).status_code == 403


def test_notifications_aggregation_and_mark_read(finance_env):
    ids, TestingSession = finance_env
    headers_a = {"Authorization": f"Bearer {_make_token(ids['farmer_a'])}"}
    today = date.today()

    with TestingSession() as db:
        # Persisted unread notification
        notif = Notification(
            user_id=uuid.UUID(ids["farmer_a"]),
            farm_id=uuid.UUID(ids["farm_a1"]),
            category="scheme",
            severity="info",
            title="Karnataka Krishi Bhagya Update",
            message="Pond lining subsidy applications open in Shivamogga.",
        )
        # Upcoming activity reminder (within 7 days)
        act_due = CropActivity(
            user_id=uuid.UUID(ids["farmer_a"]),
            crop_id=uuid.UUID(ids["crop_areca"]),
            activity_type="fertilizer",
            title="Basal NPK Application",
            scheduled_date=today + timedelta(days=2),
            status="scheduled",
        )
        # Recent market record matching farmer_a's Arecanut crop
        mkt = MarketPriceRecord(
            state="Karnataka",
            district="Shivamogga",
            mandi_name="Shimoga APMC",
            commodity="Arecanut",
            variety="Rashi",
            unit="Quintal",
            min_price_inr=Decimal("44000.00"),
            max_price_inr=Decimal("49500.00"),
            modal_price_inr=Decimal("47200.00"),
            price_date=today - timedelta(days=1),
            source="Agmarknet",
        )
        db.add_all([notif, act_due, mkt])
        db.commit()
        notif_id = str(notif.id)

    # Cached Open-Meteo weather forecast triggering a heavy rain advisory for farm_a1 (13.6900, 75.2400)
    weather_cache.set(
        "wx:13.6900:75.2400:7",
        (
            {
                "daily": {
                    "time": [(today + timedelta(days=1)).isoformat()],
                    "temperature_2m_min": [21.0],
                    "temperature_2m_max": [29.0],
                    "relative_humidity_2m_mean": [88.0],
                    "precipitation_sum": [52.0],
                    "precipitation_probability_max": [90],
                    "wind_speed_10m_max": [18.0],
                    "weather_code": [65],
                }
            },
            datetime.now(timezone.utc),
        ),
        ttl_seconds=900,
    )

    res = client.get("/api/v1/notifications", headers=headers_a)
    assert res.status_code == 200
    data = res.json()
    categories = {item["category"] for item in data["items"]}
    # Expect: system (onboarding incomplete), scheme (persisted), activity (crop planner), weather (cache), market (recent APMC)
    assert {"system", "scheme", "activity", "weather", "market"}.issubset(categories)
    assert data["unread_count"] >= 5

    # Mark persisted notification read
    marked = client.patch(f"/api/v1/notifications/{notif_id}/read", headers=headers_a)
    assert marked.status_code == 200
    assert marked.json()["is_read"] is True

    # Mark-all-read marks remaining persisted notifications cleanly
    all_read = client.post("/api/v1/notifications/mark-all-read", headers=headers_a)
    assert all_read.status_code == 200
    assert all_read.json()["updated_count"] == 0

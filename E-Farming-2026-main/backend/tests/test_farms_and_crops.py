import time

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
SUPABASE_URL = "https://crops-test.supabase.co"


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


def _setup_sqlite_engine(url: str, *, use_static_pool: bool = False):
    kwargs = {"connect_args": {"check_same_thread": False}}
    if use_static_pool:
        kwargs["poolclass"] = StaticPool
    engine = create_engine(url, **kwargs)

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    return engine, sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def farms_crops_env():
    engine, TestingSession = _setup_sqlite_engine("sqlite+pysqlite:///:memory:", use_static_pool=True)

    farmer_a_id = "11111111-1111-1111-1111-111111111111"
    farmer_b_id = "22222222-2222-2222-2222-222222222222"

    with TestingSession() as db:
        import uuid

        db.add_all(
            [
                UserProfile(
                    id=uuid.UUID(farmer_a_id),
                    full_name="Shankarappa",
                    email="shankar@karnataka.example",
                    district="Shivamogga",
                    taluk="Thirthahalli",
                ),
                UserProfile(
                    id=uuid.UUID(farmer_b_id),
                    full_name="Savitha",
                    email="savitha@karnataka.example",
                    district="Dakshina Kannada",
                    taluk="Puttur",
                ),
            ]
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
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
    )
    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield {
            "farmer_a_id": farmer_a_id,
            "farmer_b_id": farmer_b_id,
            "headers_a": {"Authorization": f"Bearer {_make_token(farmer_a_id, 'shankar@karnataka.example')}"},
            "headers_b": {"Authorization": f"Bearer {_make_token(farmer_b_id, 'savitha@karnataka.example')}"},
        }
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_priority_crop_catalog_and_limitations() -> None:
    """Catalog returns all 6 ICAR/UAS priority crops and explicit limitations."""
    resp = client.get("/api/v1/crops/catalog")
    assert resp.status_code == 200
    body = resp.json()
    names = {item["crop_name"] for item in body["items"]}
    assert {"Arecanut", "Coconut", "Paddy", "Banana", "Cashew", "Black pepper"}.issubset(names)
    assert "Consult your local Karnataka" in body["limitation_notice"]


def test_farm_crud_crop_lifecycle_activities_and_ownership(farms_crops_env) -> None:
    """Test creating/updating/deleting farms, crops, activities, and strict cross-farmer isolation."""
    headers_a = farms_crops_env["headers_a"]
    headers_b = farms_crops_env["headers_b"]

    # 1. Create two farms for Farmer A
    f1 = client.post(
        "/api/v1/farms",
        headers=headers_a,
        json={
            "name": "Malnad Arecanut Garden",
            "land_area": 3.0,
            "area_unit": "acres",
            "location": "Thirthahalli Road",
            "district": "Shivamogga",
            "taluk": "Thirthahalli",
            "soil_type": "Laterite Soil",
            "irrigation_type": "drip",
        },
    )
    assert f1.status_code == 201
    farm1_id = f1.json()["id"]

    f2 = client.post(
        "/api/v1/farms",
        headers=headers_a,
        json={
            "name": "Lowland Paddy Parcel",
            "land_area": 40,
            "area_unit": "guntas",
            "location": "Tunga Basin",
            "district": "Shivamogga",
            "taluk": "Thirthahalli",
            "irrigation_type": "canal",
        },
    )
    assert f2.status_code == 201
    assert float(f2.json()["area_acres"]) == pytest.approx(1.0, abs=1e-4)
    farm2_id = f2.json()["id"]

    # 2. Update farm 1
    upd_f1 = client.put(
        f"/api/v1/farms/{farm1_id}",
        headers=headers_a,
        json={
            "name": "Malnad Arecanut & Pepper Garden",
            "land_area": 3.5,
            "area_unit": "acres",
            "location": "Thirthahalli Main Road",
            "district": "Shivamogga",
            "taluk": "Thirthahalli",
            "soil_type": "Laterite Soil",
            "irrigation_type": "drip",
            "is_active": True,
        },
    )
    assert upd_f1.status_code == 200
    assert upd_f1.json()["name"] == "Malnad Arecanut & Pepper Garden"

    # 3. Add verified Arecanut crop + unsupported custom variety crop
    c1 = client.post(
        "/api/v1/crops",
        headers=headers_a,
        json={
            "farm_id": farm1_id,
            "crop_name": "Arecanut",
            "variety": "Mangala",
            "season": "Perennial",
            "sowing_date": "2026-06-15",
            "planted_area_acres": 2.5,
            "growth_stage": "Bearing / Productive (5th Year Onward)",
        },
    )
    assert c1.status_code == 201
    crop1 = c1.json()
    assert crop1["support_advisory"]["crop_supported"] is True
    assert crop1["support_advisory"]["variety_verified"] is True
    assert "ICAR-CPCRI" in crop1["support_advisory"]["source_authority"]

    c_custom = client.post(
        "/api/v1/crops",
        headers=headers_a,
        json={
            "farm_id": farm1_id,
            "crop_name": "Paddy",
            "variety": "Local Heritage Cultivar",
            "season": "Kharif",
            "sowing_date": "2026-07-01",
            "planted_area_acres": 1.0,
        },
    )
    assert c_custom.status_code == 201
    assert c_custom.json()["support_advisory"]["variety_verified"] is False
    assert "not listed among AGRONEX" in c_custom.json()["support_advisory"]["limitation_notice"]

    # Reject planted area > farm total area
    too_big = client.post(
        "/api/v1/crops",
        headers=headers_a,
        json={
            "farm_id": farm2_id,
            "crop_name": "Paddy",
            "variety": "KRH-2",
            "season": "Kharif",
            "sowing_date": "2026-07-01",
            "planted_area_acres": 5.0,
        },
    )
    assert too_big.status_code == 422

    # 4. Retrieve & update crop (status -> harvested)
    crop1_id = crop1["id"]
    get_c1 = client.get(f"/api/v1/crops/{crop1_id}", headers=headers_a)
    assert get_c1.status_code == 200
    assert get_c1.json()["crop_name"] == "Arecanut"

    upd_c1 = client.put(
        f"/api/v1/crops/{crop1_id}",
        headers=headers_a,
        json={
            "crop_name": "Arecanut",
            "variety": "Mangala",
            "season": "Perennial",
            "sowing_date": "2026-06-15",
            "actual_harvest_date": "2026-12-01",
            "planted_area_acres": 2.5,
            "growth_stage": "Bearing / Productive (5th Year Onward)",
            "status": "harvested",
        },
    )
    assert upd_c1.status_code == 200
    assert upd_c1.json()["status"] == "harvested"

    # 5. Crop activities: create, complete, list
    act = client.post(
        "/api/v1/crops/activities",
        headers=headers_a,
        json={
            "crop_id": crop1_id,
            "activity_type": "inspection",
            "title": "Check bunch maturity",
            "scheduled_date": "2026-12-04",
        },
    )
    assert act.status_code == 201
    act_id = act.json()["id"]

    act_done = client.put(
        f"/api/v1/crops/activities/{act_id}",
        headers=headers_a,
        json={
            "activity_type": "inspection",
            "title": "Check bunch maturity",
            "scheduled_date": "2026-12-04",
            "status": "completed",
        },
    )
    assert act_done.status_code == 200
    assert act_done.json()["completed_at"] is not None

    # 6. Verify crop & activity ownership (Farmer B cannot read/update/delete Farmer A's records)
    assert client.get("/api/v1/crops", headers=headers_b).json()["items"] == []
    assert client.get(f"/api/v1/crops/{crop1_id}", headers=headers_b).status_code == 403
    assert client.delete(f"/api/v1/crops/{crop1_id}", headers=headers_b).status_code == 403
    assert client.delete(f"/api/v1/crops/activities/{act_id}", headers=headers_b).status_code == 403

    # Farmer B cannot add a crop onto Farmer A's farm
    b_on_a_farm = client.post(
        "/api/v1/crops",
        headers=headers_b,
        json={
            "farm_id": farm1_id,
            "crop_name": "Coconut",
            "season": "Perennial",
            "sowing_date": "2026-07-01",
            "planted_area_acres": 1.0,
        },
    )
    assert b_on_a_farm.status_code == 403

    # 7. Delete farm 2 cleanly
    del_f2 = client.delete(f"/api/v1/farms/{farm2_id}", headers=headers_a)
    assert del_f2.status_code == 204
    assert client.get(f"/api/v1/farms/{farm2_id}", headers=headers_a).status_code == 404


def test_data_persistence_across_database_restart(tmp_path) -> None:
    """Verify farms, crops, and activities persist across engine/session restarts."""
    db_file = tmp_path / "agronex_restart.db"
    db_url = f"sqlite+pysqlite:///{db_file}"

    import uuid

    farmer_id = "33333333-3333-3333-3333-333333333333"
    headers = {"Authorization": f"Bearer {_make_token(farmer_id, 'persist@karnataka.example')}"}
    settings = Settings(
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
    )

    # First lifecycle (pre-restart)
    engine1, Session1 = _setup_sqlite_engine(db_url)
    with Session1() as db:
        db.add(UserProfile(id=uuid.UUID(farmer_id), full_name="Persist Farmer"))
        db.commit()

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_db] = lambda: (yield from _iter_session(Session1))
    try:
        farm_resp = client.post(
            "/api/v1/farms",
            headers=headers,
            json={
                "name": "Puttur Cashew Slope",
                "land_area": 2.0,
                "area_unit": "acres",
                "location": "Puttur",
                "district": "Dakshina Kannada",
                "taluk": "Puttur",
                "irrigation_type": "rainfed",
            },
        )
        assert farm_resp.status_code == 201
        farm_id = farm_resp.json()["id"]

        crop_resp = client.post(
            "/api/v1/crops",
            headers=headers,
            json={
                "farm_id": farm_id,
                "crop_name": "Cashew",
                "variety": "Bhaskara",
                "season": "Perennial",
                "sowing_date": "2026-06-20",
                "planted_area_acres": 2.0,
            },
        )
        assert crop_resp.status_code == 201
        crop_id = crop_resp.json()["id"]

        act_resp = client.post(
            "/api/v1/crops/activities",
            headers=headers,
            json={
                "crop_id": crop_id,
                "activity_type": "weeding",
                "title": "Basin weeding",
                "scheduled_date": "2026-08-15",
            },
        )
        assert act_resp.status_code == 201
    finally:
        app.dependency_overrides.clear()
        engine1.dispose()

    # Second lifecycle (simulated restart with brand-new engine & session factory)
    engine2, Session2 = _setup_sqlite_engine(db_url)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_db] = lambda: (yield from _iter_session(Session2))
    try:
        farms_after = client.get("/api/v1/farms", headers=headers)
        assert farms_after.status_code == 200
        assert len(farms_after.json()["items"]) == 1
        assert farms_after.json()["items"][0]["name"] == "Puttur Cashew Slope"

        crops_after = client.get("/api/v1/crops", headers=headers)
        assert crops_after.status_code == 200
        assert crops_after.json()["items"][0]["variety"] == "Bhaskara"

        acts_after = client.get("/api/v1/crops/activities", headers=headers)
        assert acts_after.status_code == 200
        assert acts_after.json()["items"][0]["title"] == "Basin weeding"
    finally:
        app.dependency_overrides.clear()
        engine2.dispose()


def _iter_session(session_factory):
    db = session_factory()
    try:
        yield db
    finally:
        db.close()

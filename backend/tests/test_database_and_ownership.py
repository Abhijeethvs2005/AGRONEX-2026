import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core.exceptions import AuthorizationError, NotFoundError
from app.models import (
    AIConversation,
    AIMessage,
    Base,
    Crop,
    CropActivity,
    CropHealthRecord,
    Expense,
    Farm,
    Income,
    MarketPriceRecord,
    Notification,
    SoilRecord,
    UserProfile,
)
from app.repositories.base import UserOwnedRepository

EXPECTED_TABLES = {
    "user_profiles",
    "farms",
    "crops",
    "crop_activities",
    "soil_records",
    "expenses",
    "income",
    "ai_conversations",
    "ai_messages",
    "notifications",
    "market_price_records",
    "crop_health_records",
}


@pytest.fixture()
def db_session() -> Session:
    """Provide an isolated in-memory SQLite session with FK enforcement for ORM tests."""
    engine = create_engine("sqlite+pysqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_all_12_tables_registered_in_metadata() -> None:
    """Verify all 12 normalized tables exist in SQLAlchemy Base.metadata."""
    assert EXPECTED_TABLES.issubset(set(Base.metadata.tables.keys()))


def test_supabase_sql_migration_covers_all_tables_and_rls() -> None:
    """Verify reproducible SQL migration defines all 12 tables and RLS policies."""
    sql_path = Path(__file__).resolve().parents[1] / "supabase" / "migrations" / "001_initial_schema.sql"
    assert sql_path.exists()
    sql_text = sql_path.read_text(encoding="utf-8")

    for table in EXPECTED_TABLES:
        assert f"CREATE TABLE IF NOT EXISTS public.{table}" in sql_text
        assert f"public.{table} ENABLE ROW LEVEL SECURITY" in sql_text

    assert "(SELECT auth.uid()) = user_id" in sql_text
    assert "(SELECT auth.uid()) = id" in sql_text


def test_relational_crud_and_farmer_ownership_isolation(db_session: Session) -> None:
    """Verify relational persistence across tables and strict isolation between farmers."""
    farmer_a_id = uuid.uuid4()
    farmer_b_id = uuid.uuid4()

    farmer_a = UserProfile(
        id=farmer_a_id,
        full_name="Ramesh Gowda",
        phone="+919845000001",
        preferred_language="kn",
        district="Mandya",
        taluk="Mandya",
    )
    farmer_b = UserProfile(
        id=farmer_b_id,
        full_name="Lakshmi Devi",
        phone="+919845000002",
        preferred_language="en",
        district="Hassan",
        taluk="Alur",
    )
    db_session.add_all([farmer_a, farmer_b])
    db_session.commit()

    farm_repo = UserOwnedRepository(Farm, db_session)
    crop_repo = UserOwnedRepository(Crop, db_session)
    expense_repo = UserOwnedRepository(Expense, db_session)
    income_repo = UserOwnedRepository(Income, db_session)
    conv_repo = UserOwnedRepository(AIConversation, db_session)
    notif_repo = UserOwnedRepository(Notification, db_session)
    soil_repo = UserOwnedRepository(SoilRecord, db_session)
    health_repo = UserOwnedRepository(CropHealthRecord, db_session)

    farm_a = farm_repo.create(
        Farm(
            user_id=farmer_a_id,
            name="Cauvery Plot",
            district="Mandya",
            taluk="Mandya",
            land_area=Decimal("2.50"),
            area_unit="acres",
            area_acres=Decimal("2.50"),
            irrigation_type="canal",
        )
    )
    farm_b = farm_repo.create(
        Farm(
            user_id=farmer_b_id,
            name="Hassan Dryland Plot",
            district="Hassan",
            taluk="Alur",
            land_area=Decimal("3.00"),
            area_unit="acres",
            area_acres=Decimal("3.00"),
            irrigation_type="rainfed",
        )
    )

    crop_a = crop_repo.create(
        Crop(
            user_id=farmer_a_id,
            farm_id=farm_a.id,
            crop_name="Finger Millet (Ragi)",
            variety="GPU-28",
            season="Kharif",
            sowing_date=date(2026, 7, 15),
            planted_area_acres=Decimal("1.50"),
        )
    )
    crop_b = crop_repo.create(
        Crop(
            user_id=farmer_b_id,
            farm_id=farm_b.id,
            crop_name="Maize",
            season="Kharif",
            sowing_date=date(2026, 7, 20),
            planted_area_acres=Decimal("2.00"),
        )
    )

    db_session.add(
        CropActivity(
            user_id=farmer_a_id,
            crop_id=crop_a.id,
            activity_type="weeding",
            title="Inter-cultivation weeding",
            scheduled_date=date(2026, 8, 10),
        )
    )
    soil_repo.create(
        SoilRecord(
            user_id=farmer_a_id,
            farm_id=farm_a.id,
            sample_date=date(2026, 6, 25),
            ph_level=Decimal("6.50"),
            nitrogen_kg_ha=Decimal("240.00"),
        )
    )
    expense_repo.create(
        Expense(
            user_id=farmer_a_id,
            farm_id=farm_a.id,
            crop_id=crop_a.id,
            category="fertilizer",
            description="Urea",
            amount_inr=Decimal("540.00"),
            expense_date=date(2026, 8, 1),
        )
    )
    income_repo.create(
        Income(
            user_id=farmer_b_id,
            farm_id=farm_b.id,
            crop_id=crop_b.id,
            source_type="crop_sale",
            description="Maize sale",
            amount_inr=Decimal("18500.00"),
            income_date=date(2026, 11, 15),
        )
    )
    conv_a = conv_repo.create(
        AIConversation(user_id=farmer_a_id, farm_id=farm_a.id, title="Ragi nutrient plan")
    )
    db_session.add(
        AIMessage(
            user_id=farmer_a_id,
            conversation_id=conv_a.id,
            sender_role="user",
            content="When should I apply second split of nitrogen?",
        )
    )
    notif_repo.create(
        Notification(
            user_id=farmer_a_id,
            farm_id=farm_a.id,
            category="weather",
            severity="warning",
            title="Light rain expected",
            message="15 mm expected tomorrow evening.",
        )
    )
    health_repo.create(
        CropHealthRecord(
            user_id=farmer_a_id,
            farm_id=farm_a.id,
            crop_id=crop_a.id,
            crop_name="Ragi",
            image_storage_path="scans/sample-leaf.jpg",
            status="pending",
        )
    )
    db_session.add(
        MarketPriceRecord(
            state="Karnataka",
            district="Mandya",
            mandi_name="Mandya APMC",
            commodity="Ragi",
            min_price_inr=Decimal("3700.00"),
            max_price_inr=Decimal("4000.00"),
            modal_price_inr=Decimal("3890.00"),
            price_date=date(2026, 12, 4),
        )
    )
    db_session.commit()

    # Farmer A sees only Farmer A's records
    a_farms = farm_repo.list_for_user(farmer_a_id)
    assert [f.id for f in a_farms] == [farm_a.id]
    assert farm_repo.get_for_user(farm_b.id, farmer_a_id) is None

    # Cross-farmer reads/deletes raise AuthorizationError (403)
    with pytest.raises(AuthorizationError):
        farm_repo.get_owned_or_raise(farm_b.id, farmer_a_id)
    with pytest.raises(AuthorizationError):
        crop_repo.delete_for_user(crop_b.id, farmer_a_id)
    assert crop_repo.get(crop_b.id) is not None

    # Non-existent ID raises NotFoundError (404)
    with pytest.raises(NotFoundError):
        farm_repo.get_owned_or_raise(uuid.uuid4(), farmer_a_id)

    # Farmer A has zero income records (Farmer B's income is isolated)
    assert income_repo.list_for_user(farmer_a_id) == []
    assert len(income_repo.list_for_user(farmer_b_id)) == 1


def test_database_check_constraints_enforced(db_session: Session) -> None:
    """Verify CHECK constraints reject invalid farm acreage and negative expense amounts."""
    farmer_id = uuid.uuid4()
    db_session.add(UserProfile(id=farmer_id, full_name="Test Farmer"))
    db_session.commit()

    db_session.add(
        Farm(
            user_id=farmer_id,
            name="Invalid Zero Plot",
            district="Mandya",
            taluk="Mandya",
            land_area=Decimal("0.00"),
            area_unit="acres",
            area_acres=Decimal("0.00"),
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.add(
        Expense(
            user_id=farmer_id,
            category="seeds",
            description="Invalid negative expense",
            amount_inr=Decimal("-10.00"),
            expense_date=date(2026, 12, 4),
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

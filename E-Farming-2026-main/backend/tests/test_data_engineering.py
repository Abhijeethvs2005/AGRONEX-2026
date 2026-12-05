import math
import time
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.data_engineering import (
    ingest_market_records_to_db,
    normalize_commodity_name,
    normalize_crop_name,
    parse_nasa_power_daily,
    parse_optional_number,
    standardize_area_to_acres,
    standardize_price_to_quintal,
    standardize_weight_to_tonnes,
    standardize_wind_to_kph,
    validate_and_normalize_market_batch,
)
from app.database.session import get_db
from app.main import app
from app.models import Base, KnowledgeChunk, MarketPriceRecord
from app.rag.ingestion import ingest_knowledge_base, load_local_kb_chunks
from app.rag.llm import StructuredLLMOutput
from app.rag.retriever import retrieve_relevant_chunks

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://data-eng-test.supabase.co"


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
def data_eng_env():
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
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        LLM_API_KEY="test-key",
        LLM_MODEL="gemini-2.5-flash",
    )
    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield TestingSession, settings
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_commodity_crop_unit_normalization_and_missing_value_safety():
    # Commodity aliases -> canonical Agmarknet/AGRONEX names
    assert normalize_commodity_name("Areca Nut (Supari)") == "Arecanut"
    assert normalize_commodity_name("Paddy(Dhan)(Common)") == "Paddy"
    assert normalize_commodity_name("Ball Copra / Dry") == "Coconut"
    assert normalize_commodity_name("Elakki Bale") == "Banana"
    assert normalize_commodity_name("Raw Cashewnut") == "Cashew"
    assert normalize_commodity_name("Kali Mirch") == "Black pepper"

    # Crop aliases (English, Kannada transliteration, botanical)
    assert normalize_crop_name("Oryza sativa") == "Paddy"
    assert normalize_crop_name("adike") == "Arecanut"
    assert normalize_crop_name("Thengu") == "Coconut"
    assert normalize_crop_name("Kari Menasu") == "Black pepper"

    # Price, weight, area, wind unit conversions
    assert standardize_price_to_quintal("420", "Kg") == Decimal("42000.00")
    assert standardize_price_to_quintal("24000", "Tonne") == Decimal("2400.00")
    assert standardize_weight_to_tonnes("1500", "Kg") == Decimal("1.50")
    assert standardize_weight_to_tonnes("45", "Quintal") == Decimal("4.50")
    assert standardize_area_to_acres("2", "hectares") == Decimal("4.94")
    assert standardize_wind_to_kph("5", "m/s") == Decimal("18.00")

    # Missing/sentinel values must NEVER become 0; real zero stays 0
    for sentinel in (None, "", "NA", "N/A", "-", "--", "NR", "Unavailable", "-999", -999.0, float("nan")):
        assert parse_optional_number(sentinel) is None
    assert parse_optional_number("0") == Decimal("0")


def test_market_batch_validation_dedup_provenance_and_demo_blocking(data_eng_env):
    TestingSession, _ = data_eng_env
    today_str = date.today().strftime("%d/%m/%Y")

    raw_batch = [
        # Duplicate #1 without arrivals
        {
            "state": "Karnataka",
            "district": "Shivamogga",
            "market": "Shivamogga APMC",
            "commodity": "Areca Nut (Supari)",
            "variety": "Rashi",
            "arrival_date": today_str,
            "price_unit": "Kg",
            "min_price": "385",
            "max_price": "460",
            "modal_price": "430",
            "arrivals_in_tonnes": "NA",
        },
        # Duplicate #2 for same key WITH arrivals -> should replace #1 & increment duplicates_removed
        {
            "state": "Karnataka",
            "district": "Shivamogga",
            "market": "Shivamogga APMC",
            "commodity": "Arecanut",
            "variety": "Rashi",
            "arrival_date": today_str,
            "price_unit": "Quintal",
            "min_price": "38500",
            "max_price": "46000",
            "modal_price": "43000",
            "arrivals_in_tonnes": "42.5",
        },
        # Record with missing arrival -> must stay None, never 0
        {
            "state": "Karnataka",
            "district": "Mandya",
            "market": "Mandya APMC",
            "commodity": "Paddy(Dhan)(Common)",
            "variety": "BPT-5204",
            "arrival_date": today_str,
            "min_price": "2250",
            "max_price": "2540",
            "modal_price": "2410",
            "arrivals_in_tonnes": "-",
        },
        # Invalid inverted spread (max < min) -> rejected
        {
            "state": "Karnataka",
            "district": "Kodagu",
            "market": "Madikeri APMC",
            "commodity": "Black pepper",
            "variety": "FAQ",
            "arrival_date": today_str,
            "min_price": "60000",
            "max_price": "50000",
            "modal_price": "55000",
        },
    ]

    valid, batch_report = validate_and_normalize_market_batch(
        raw_batch,
        source_name="Agmarknet (data.gov.in)",
        source_url="https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
    )
    assert batch_report.records_received == 4
    assert batch_report.records_valid == 2
    assert batch_report.records_rejected == 1
    assert batch_report.duplicates_removed == 1

    by_comm = {r.commodity: r for r in valid}
    assert by_comm["Arecanut"].arrival_tonnes == Decimal("42.50")
    assert by_comm["Paddy"].arrival_tonnes is None
    assert by_comm["Arecanut"].fetched_at is not None

    # Create a demo record and verify ingest_market_records_to_db rejects it from real DB
    demo_records, _ = validate_and_normalize_market_batch(
        [raw_batch[2]],
        source_name="Demo Sample",
        is_demo_data=True,
    )
    with TestingSession() as db:
        db_report = ingest_market_records_to_db(db, [*valid, *demo_records])
        assert db_report.records_inserted == 2
        assert db_report.records_rejected == 1
        rows = list(db.scalars(select(MarketPriceRecord)).all())
        assert len(rows) == 2

        # Re-ingesting updates cleanly without duplicating rows
        re_report = ingest_market_records_to_db(db, valid)
        assert re_report.records_updated == 2
        assert re_report.records_inserted == 0


def test_nasa_power_daily_parser_missing_sentinel_and_wind_conversion():
    payload = {
        "geometry": {"coordinates": [75.5681, 13.9299, 580.0]},
        "properties": {
            "parameter": {
                "T2M_MAX": {"20261101": 31.4, "20261102": -999.0},
                "T2M_MIN": {"20261101": 19.2, "20261102": 18.8},
                "PRECTOTCORR": {"20261101": 12.6, "20261102": -999},
                "RH2M": {"20261101": 79.0, "20261102": 81.5},
                "WS2M": {"20261101": 3.0, "20261102": -999.0},
                "ALLSKY_SFC_SW_DWN": {"20261101": 4.85, "20261102": 5.10},
            }
        },
    }
    obs = parse_nasa_power_daily(payload)
    assert len(obs) == 2
    assert obs[0].observation_date == date(2026, 11, 1)
    assert obs[0].wind_speed_kph == pytest.approx(10.8)  # 3.0 m/s * 3.6
    assert obs[0].source.startswith("NASA POWER")
    # Day 2 missing sentinels (-999) strictly preserved as None, never 0
    assert obs[1].temp_max_c is None
    assert obs[1].precipitation_mm is None
    assert obs[1].wind_speed_kph is None


def test_rag_kb_organization_by_metadata_filters_and_citations(data_eng_env, monkeypatch):
    TestingSession, settings = data_eng_env
    local_chunks = load_local_kb_chunks()
    assert len(local_chunks) >= 5

    with TestingSession() as db:
        stats = ingest_knowledge_base(db=db, settings=settings, with_embeddings=False)
        assert stats["chunks_ingested"] == len(local_chunks)

        # Idempotent re-ingestion does not duplicate rows
        stats2 = ingest_knowledge_base(db=db, settings=settings, with_embeddings=False)
        assert stats2["chunks_ingested"] == len(local_chunks)
        assert len(list(db.scalars(select(KnowledgeChunk)).all())) == len(local_chunks)

        # Filter retrieval by crop, region, topic, source, and publication_date
        by_crop = retrieve_relevant_chunks("varieties", db, settings, crop="adike")
        assert len(by_crop) >= 1
        assert all("Arecanut" in c.crop_topic for c in by_crop)

        by_region = retrieve_relevant_chunks("drainage", db, settings, region="Malnad")
        assert len(by_region) >= 1
        assert all("Malnad" in c.region for c in by_region)

        by_topic = retrieve_relevant_chunks("contour", db, settings, topic="Land Resource Inventory")
        assert len(by_topic) >= 1
        assert all("Land Resource Inventory" in c.topic for c in by_topic)

        by_source = retrieve_relevant_chunks("varieties", db, settings, source="UAS Bengaluru")
        assert len(by_source) >= 1
        assert all("UAS Bengaluru" in c.authority for c in by_source)

        by_date = retrieve_relevant_chunks("", db, settings, publication_date="2024-03-01")
        assert len(by_date) >= 1
        assert all(c.publication_date == "2024-03-01" for c in by_date)

    # HTTP knowledge search endpoint reflects organized filters
    api_resp = client.get("/api/v1/assistant/knowledge?crop=Paddy&source=UAS")
    assert api_resp.status_code == 200
    items = api_resp.json()["items"]
    assert len(items) >= 1
    assert items[0]["topic"] == "Crop Stages & Varieties"
    assert items[0]["publication_date"] == "2024-01-01"
    assert items[0]["source_url"] == "https://uasbangalore.edu.in/"

    # Assistant /chat includes rich SourceCitation fields
    def _mock_llm(**_kwargs):
        return StructuredLLMOutput(
            answer="Refer to ICAR-CPCRI guidelines for Mangala arecanut care.",
            recommendations=["Ensure drainage in Malnad tracts."],
        )

    monkeypatch.setattr("app.services.assistant_service.generate_structured_rag_answer", _mock_llm)
    headers = {"Authorization": f"Bearer {_make_token('11111111-1111-1111-1111-111111111111')}"}
    chat_resp = client.post(
        "/api/v1/assistant/chat",
        headers=headers,
        json={"message": "What are recommended Mangala arecanut drainage tips?"},
    )
    assert chat_resp.status_code == 200
    citations = chat_resp.json()["message"]["sources"]
    assert len(citations) >= 1
    assert any(c.get("publication_date") and c.get("topic") and c.get("region") for c in citations)

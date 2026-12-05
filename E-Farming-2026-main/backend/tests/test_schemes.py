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
from app.core.rate_limit import rate_limiter
from app.database.session import get_db
from app.main import app
from app.models import Base, Crop, Farm, UserProfile

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://schemes-test.supabase.co"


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
def schemes_env():
    rate_limiter.clear()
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

    farmer_a_id = "aaaaaaaa-1111-1111-1111-111111111111"
    farmer_b_id = "bbbbbbbb-2222-2222-2222-222222222222"

    settings = Settings(
        _env_file=None,
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        LLM_PROVIDER="gemini",
        LLM_MODEL="gemini-3.5-flash-lite",
        LLM_API_KEY="test-key",
    )

    with TestingSession() as db:
        db.add_all(
            [
                UserProfile(
                    id=uuid.UUID(farmer_a_id),
                    full_name="Savitha Gowda",
                    email="savitha@tumakuru.example",
                    state="Karnataka",
                    district="Tumakuru",
                    taluk="Sira",
                    farmer_category="small",
                    preferred_language="en",
                    onboarding_completed=True,
                ),
                UserProfile(
                    id=uuid.UUID(farmer_b_id),
                    full_name="Raghavendra Kulkarni",
                    email="raghu@dharwad.example",
                    state="Karnataka",
                    district="Dharwad",
                    taluk="Hubballi",
                    preferred_language="en",
                    onboarding_completed=True,
                ),
            ]
        )
        db.flush()

        farm_a = Farm(
            user_id=uuid.UUID(farmer_a_id),
            name="Sira Dryland Millet Plot",
            district="Tumakuru",
            taluk="Sira",
            land_area=Decimal("3.2"),
            area_unit="acres",
            area_acres=Decimal("3.2"),
            soil_type="Red Sandy Loam",
            irrigation_type="rainfed",
        )
        db.add(farm_a)
        db.flush()

        db.add(
            Crop(
                user_id=uuid.UUID(farmer_a_id),
                farm_id=farm_a.id,
                crop_name="Ragi",
                variety="GPU-28",
                season="Kharif",
                sowing_date=date(2026, 7, 1),
                planted_area_acres=Decimal("3.0"),
                growth_stage="vegetative",
                status="active",
            )
        )
        db.commit()

    def _get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield {
            "headers_a": {"Authorization": f"Bearer {_make_token(farmer_a_id, 'savitha@tumakuru.example')}"},
            "headers_b": {"Authorization": f"Bearer {_make_token(farmer_b_id, 'raghu@dharwad.example')}"},
        }
    finally:
        rate_limiter.clear()
        app.dependency_overrides.clear()
        engine.dispose()


def test_schemes_listing_filters_details_and_categories(schemes_env) -> None:
    """Verify catalog seeding, search, multi-facet filters, categories, and scheme details."""
    headers = schemes_env["headers_a"]

    # Unauthenticated request rejected
    assert client.get("/api/v1/schemes").status_code == 401

    # 1. Full listing & stats
    res = client.get("/api/v1/schemes", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["stats"]["total_schemes"] == 16
    assert body["stats"]["central_schemes"] == 8
    assert body["stats"]["state_schemes"] == 8
    assert body["stats"]["matching_profile_count"] >= 1

    # 2. Search by name & type filter
    q_res = client.get("/api/v1/schemes?q=PM-KISAN&scheme_type=central", headers=headers)
    assert q_res.status_code == 200
    assert q_res.json()["total"] == 1
    pmkisan = q_res.json()["items"][0]
    assert pmkisan["official_url"] == "https://pmkisan.gov.in"

    state_res = client.get("/api/v1/schemes?scheme_type=state&status=requires_confirmation", headers=headers)
    assert state_res.status_code == 200
    assert state_res.json()["total"] >= 4
    assert all(item["scheme_type"] == "state" for item in state_res.json()["items"])

    # 3. Categories endpoint
    cats = client.get("/api/v1/schemes/categories", headers=headers)
    assert cats.status_code == 200
    assert "central" in cats.json()["scheme_types"]
    assert "state" in cats.json()["scheme_types"]
    assert len(cats.json()["categories"]) >= 5

    # 4. Detail endpoint
    detail = client.get(f"/api/v1/schemes/{pmkisan['id']}", headers=headers)
    assert detail.status_code == 200
    d_body = detail.json()
    assert len(d_body["objectives"]) >= 1
    assert len(d_body["required_documents"]) >= 2
    assert len(d_body["application_process"]) >= 2
    assert len(d_body["faqs"]) >= 1

    # Unknown scheme -> 404
    missing = client.get(f"/api/v1/schemes/{uuid.uuid4()}", headers=headers)
    assert missing.status_code == 404


def test_eligibility_checker_profile_prefill_ai_and_isolation(schemes_env, monkeypatch) -> None:
    """Verify profile reuse, rule evaluation, Gemini guidance + fallback, persistence, and user isolation."""
    headers_a = schemes_env["headers_a"]
    headers_b = schemes_env["headers_b"]

    schemes = client.get("/api/v1/schemes", headers=headers_a).json()["items"]
    pmkisan = next(s for s in schemes if s["slug"] == "pm-kisan")
    pmksy = next(s for s in schemes if s["slug"] == "pmksy")
    raitha_siri = next(s for s in schemes if s["slug"] == "raitha-siri")

    # 1. Profile prefill exposes Farmer A's Tumakuru/Sira, 3.2 acres, Ragi, rainfed
    my_init = client.get("/api/v1/schemes/my-eligibility", headers=headers_a)
    assert my_init.status_code == 200
    prefill = my_init.json()["profile_prefill"]
    assert prefill["district"] == "Tumakuru"
    assert prefill["taluk"] == "Sira"
    assert prefill["landholding_acres"] == 3.2
    assert "Ragi" in prefill["crop_types"]
    assert prefill["irrigation_available"] is False

    # 2. Mock Gemini JSON response for PM-KISAN (likely eligible when owner)
    req = httpx.Request("POST", "https://generativelanguage.googleapis.com/v1beta/models/x:generateContent")
    ai_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": (
                                '{"explanations": {"'
                                + pmkisan["id"]
                                + '": "Preliminary fit looks positive because you hold land in Karnataka; final approval requires PM-KISAN e-KYC and land seeding verification."}}'
                            )
                        }
                    ]
                }
            }
        ]
    }
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(200, json=ai_payload, request=req))

    res_ok = client.post(
        "/api/v1/schemes/check-eligibility",
        headers=headers_a,
        json={"scheme_id": pmkisan["id"], "ownership_status": "owner", "use_ai_guidance": True},
    )
    assert res_ok.status_code == 200
    body_ok = res_ok.json()
    assert "district" in body_ok["prefilled_from_profile"]
    assert body_ok["results"][0]["status_label"] == "Likely Eligible"
    assert body_ok["results"][0]["ai_guidance_used"] is True
    assert "PM-KISAN e-KYC" in body_ok["results"][0]["explanation"]

    # 3. Tenant farmer on PM-KISAN -> Likely Not Eligible; Gemini outage gracefully falls back to rule engine
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: (_ for _ in ()).throw(httpx.ConnectError("offline")))
    res_tenant = client.post(
        "/api/v1/schemes/check-eligibility",
        headers=headers_a,
        json={"scheme_id": pmkisan["id"], "ownership_status": "tenant", "use_ai_guidance": True},
    )
    assert res_tenant.status_code == 200
    assert res_tenant.json()["results"][0]["status_label"] == "Likely Not Eligible"
    assert res_tenant.json()["results"][0]["ai_guidance_used"] is False

    # 4. Missing ownership_status on Raitha Siri -> Additional Information Required
    res_missing = client.post(
        "/api/v1/schemes/check-eligibility",
        headers=headers_a,
        json={"scheme_id": raitha_siri["id"], "use_ai_guidance": False},
    )
    assert res_missing.status_code == 200
    assert res_missing.json()["results"][0]["status_label"] == "Additional Information Required"

    # 5. Complete inputs on Raitha Siri (requires_confirmation state scheme) -> Eligibility Verification Required
    res_verify = client.post(
        "/api/v1/schemes/check-eligibility",
        headers=headers_a,
        json={
            "scheme_id": raitha_siri["id"],
            "ownership_status": "owner",
            "has_fruits_id": True,
            "use_ai_guidance": False,
        },
    )
    assert res_verify.status_code == 200
    assert res_verify.json()["results"][0]["status_label"] == "Eligibility Verification Required"

    # 6. Rainfed farm without water source on PMKSY -> Likely Not Eligible
    res_pmksy = client.post(
        "/api/v1/schemes/check-eligibility",
        headers=headers_a,
        json={"scheme_id": pmksy["id"], "ownership_status": "owner", "use_ai_guidance": False},
    )
    assert res_pmksy.status_code == 200
    assert res_pmksy.json()["results"][0]["status_label"] == "Likely Not Eligible"

    # 7. Saved checks persisted for Farmer A and strictly isolated from Farmer B
    hist_a = client.get("/api/v1/schemes/my-eligibility", headers=headers_a).json()
    hist_b = client.get("/api/v1/schemes/my-eligibility", headers=headers_b).json()
    assert hist_a["total"] == 5
    assert hist_b["total"] == 0


def test_rsk_guidance_endpoint(schemes_env) -> None:
    """Verify Karnataka RSK directory guidance returns official portals and taluks without fake addresses."""
    res = client.get("/api/v1/schemes/rsk?district=Tumakuru&taluk=Sira", headers=schemes_env["headers_a"])
    assert res.status_code == 200
    body = res.json()
    assert body["selected_district"] == "Tumakuru"
    assert body["selected_taluk"] == "Sira"
    assert "Sira" in body["taluks_for_district"]
    assert body["official_portal_url"] == "https://raitamitra.karnataka.gov.in"
    assert body["raitha_call_center_helpline"] == "1800-425-3553"
    assert len(body["standard_rsk_services"]) >= 3

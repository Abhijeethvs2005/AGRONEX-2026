import io
import time
import uuid
from datetime import date
from decimal import Decimal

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
from app.models import Base, Crop, Farm, UserProfile

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://five-modules-test.supabase.co"


def _make_token(user_id: str, email: str = "farmer@karnataka.example", admin: bool = False) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "iss": f"{SUPABASE_URL}/auth/v1",
        "exp": int(time.time()) + 600,
    }
    if admin:
        payload["app_metadata"] = {"role": "admin"}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (80, 80), color=(40, 140, 50)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def modules_env():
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

    farmer_a = "11111111-1111-1111-1111-111111111111"
    farmer_b = "22222222-2222-2222-2222-222222222222"
    expert_u = "33333333-3333-3333-3333-333333333333"
    admin_u = "44444444-4444-4444-4444-444444444444"

    with TestingSession() as db:
        db.add_all(
            [
                UserProfile(id=uuid.UUID(farmer_a), full_name="Ramesh Farmer", email="ramesh@farm.example"),
                UserProfile(id=uuid.UUID(farmer_b), full_name="Suresh Farmer", email="suresh@farm.example"),
                UserProfile(id=uuid.UUID(expert_u), full_name="Dr. Kavitha Rao", email="kavitha@kvk.example"),
                UserProfile(
                    id=uuid.UUID(admin_u),
                    full_name="AGRONEX Admin",
                    email="admin@agronex.example",
                    account_role="admin",
                ),
            ]
        )
        db.flush()

        farm_a = Farm(
            user_id=uuid.UUID(farmer_a),
            name="Mandya Plot",
            district="Mandya",
            taluk="Mandya",
            land_area=Decimal("3.0"),
            area_unit="acres",
            area_acres=Decimal("3.0"),
            irrigation_type="canal",
        )
        db.add(farm_a)
        db.flush()

        crop_paddy = Crop(
            user_id=uuid.UUID(farmer_a),
            farm_id=farm_a.id,
            crop_name="Paddy",
            variety="Jaya",
            season="Kharif",
            sowing_date=date(2026, 6, 20),
            planted_area_acres=Decimal("2.5"),
            status="active",
        )
        crop_ragi = Crop(
            user_id=uuid.UUID(farmer_a),
            farm_id=farm_a.id,
            crop_name="Ragi",
            variety="GPU-28",
            season="Rabi",
            sowing_date=date(2026, 10, 15),
            planted_area_acres=Decimal("1.5"),
            status="active",
        )
        db.add_all([crop_paddy, crop_ragi])
        db.commit()

        ctx = {
            "farmer_a": farmer_a,
            "farmer_b": farmer_b,
            "expert_u": expert_u,
            "admin_u": admin_u,
            "farm_a": str(farm_a.id),
            "crop_paddy": str(crop_paddy.id),
            "crop_ragi": str(crop_ragi.id),
            "headers_a": {"Authorization": f"Bearer {_make_token(farmer_a, 'ramesh@farm.example')}"},
            "headers_b": {"Authorization": f"Bearer {_make_token(farmer_b, 'suresh@farm.example')}"},
            "headers_expert": {"Authorization": f"Bearer {_make_token(expert_u, 'kavitha@kvk.example')}"},
            "headers_admin": {"Authorization": f"Bearer {_make_token(admin_u, 'admin@agronex.example', admin=True)}"},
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
            ADMIN_EMAILS=["admin@agronex.example"],
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    try:
        yield ctx
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_expenses_income_finance_loans_and_reports_interconnection(modules_env) -> None:
    """Verify full interconnection across Expenses, Income, Farm Finance, Loans, and Reports."""
    h_a = modules_env["headers_a"]
    h_b = modules_env["headers_b"]
    today_str = date.today().isoformat()

    # 1. Empty state check on reports & finance
    empty_rep = client.get("/api/v1/reports/generate?report_type=overall_financial", headers=h_a)
    assert empty_rep.status_code == 200
    assert empty_rep.json()["has_data"] is False
    assert "Record farm expenses" in empty_rep.json()["empty_message"]

    # 2. Expense creation across expanded categories + title + season + receipt attachment
    e1 = client.post(
        "/api/v1/finance/expenses",
        headers=h_a,
        json={
            "farm_id": modules_env["farm_a"],
            "crop_id": modules_env["crop_paddy"],
            "title": "Tractor Diesel",
            "category": "fuel",
            "season": "Kharif",
            "description": "Land ploughing diesel fuel",
            "amount_inr": 3500,
            "expense_date": today_str,
            "payment_mode": "upi",
        },
    )
    assert e1.status_code == 201
    e1_id = e1.json()["id"]
    assert e1.json()["title"] == "Tractor Diesel"
    assert e1.json()["season"] == "Kharif"

    # Receipt attachment + ownership block
    att = client.post(
        f"/api/v1/finance/expenses/{e1_id}/receipt",
        headers=h_a,
        files={"file": ("diesel_bill.png", _png_bytes(), "image/png")},
    )
    assert att.status_code == 200
    assert att.json()["has_receipt"] is True
    assert client.get(f"/api/v1/finance/expenses/{e1_id}/receipt", headers=h_a).status_code == 200
    assert client.get(f"/api/v1/finance/expenses/{e1_id}/receipt", headers=h_b).status_code == 403

    e2 = client.post(
        "/api/v1/finance/expenses",
        headers=h_a,
        json={
            "farm_id": modules_env["farm_a"],
            "crop_id": modules_env["crop_ragi"],
            "title": "Storage Bags",
            "category": "storage",
            "season": "Rabi",
            "description": "Gunny bags & storage fumigation",
            "amount_inr": 1500,
            "expense_date": "2026-10-20",
            "payment_mode": "cash",
        },
    )
    assert e2.status_code == 201

    # Search and category filters on expenses
    fuel_list = client.get("/api/v1/finance/expenses?category=fuel&search=Tractor", headers=h_a)
    assert fuel_list.status_code == 200
    assert fuel_list.json()["total"] == 1
    assert float(fuel_list.json()["total_amount_inr"]) == pytest.approx(3500.0)
    assert float(fuel_list.json()["current_month_inr"]) == pytest.approx(3500.0)

    # 3. Income creation with Quantity * Price per Unit & Received vs Pending split
    inc1 = client.post(
        "/api/v1/finance/income",
        headers=h_a,
        json={
            "farm_id": modules_env["farm_a"],
            "crop_id": modules_env["crop_paddy"],
            "source_type": "crop_sale",
            "description": "Paddy Lot 1 Mandi Sale",
            "quantity": 10,
            "unit": "quintal",
            "price_per_unit_inr": 2400,
            "payment_status": "received",
            "payment_mode": "bank_transfer",
            "buyer_or_mandi": "Mandya APMC",
            "income_date": today_str,
        },
    )
    assert inc1.status_code == 201
    inc1_body = inc1.json()
    assert float(inc1_body["amount_inr"]) == pytest.approx(24000.0)  # 10 * 2400
    assert float(inc1_body["received_amount_inr"]) == pytest.approx(24000.0)
    assert float(inc1_body["pending_amount_inr"]) == pytest.approx(0.0)

    # Partial payment sale for Ragi
    inc2 = client.post(
        "/api/v1/finance/income",
        headers=h_a,
        json={
            "farm_id": modules_env["farm_a"],
            "crop_id": modules_env["crop_ragi"],
            "source_type": "harvest_income",
            "description": "Ragi Direct Trader Sale",
            "quantity": 500,
            "unit": "kg",
            "price_per_unit_inr": 42,
            "payment_status": "partial",
            "received_amount_inr": 10000,
            "payment_mode": "upi",
            "buyer_or_mandi": "KRS Trader",
            "income_date": "2026-10-28",
        },
    )
    assert inc2.status_code == 201
    assert float(inc2.json()["amount_inr"]) == pytest.approx(21000.0)  # 500 * 42
    assert float(inc2.json()["received_amount_inr"]) == pytest.approx(10000.0)
    assert float(inc2.json()["pending_amount_inr"]) == pytest.approx(11000.0)

    # Reject negative/invalid values
    bad_inc = client.post(
        "/api/v1/finance/income",
        headers=h_a,
        json={
            "source_type": "crop_sale",
            "description": "Invalid negative sale",
            "amount_inr": -500,
            "income_date": today_str,
        },
    )
    assert bad_inc.status_code == 422

    # 4. Loan Tracking (MUST NOT count toward farming income)
    loan = client.post(
        "/api/v1/finance/loans",
        headers=h_a,
        json={
            "farm_id": modules_env["farm_a"],
            "lender_name": "Kaveri Grameena Bank KCC",
            "loan_purpose": "Kharif input working capital",
            "principal_amount_inr": 50000,
            "interest_rate_pct": 7.0,
            "loan_date": today_str,
            "repayment_schedule": "seasonal",
            "amount_repaid_inr": 0,
        },
    )
    assert loan.status_code == 201
    loan_id = loan.json()["id"]
    assert float(loan.json()["outstanding_principal_inr"]) == pytest.approx(50000.0)

    # Atomic loan repayment separates principal & interest
    rep_over = client.post(
        f"/api/v1/finance/loans/{loan_id}/repayments",
        headers=h_a,
        json={"payment_date": today_str, "principal_paid_inr": 60000, "interest_paid_inr": 0},
    )
    assert rep_over.status_code == 422

    repay = client.post(
        f"/api/v1/finance/loans/{loan_id}/repayments",
        headers=h_a,
        json={
            "payment_date": today_str,
            "principal_paid_inr": 15000,
            "interest_paid_inr": 1750,
            "payment_mode": "bank_transfer",
        },
    )
    assert repay.status_code == 201
    loans_after = client.get("/api/v1/finance/loans", headers=h_a).json()
    assert float(loans_after["summary"]["total_outstanding_principal_inr"]) == pytest.approx(35000.0)
    assert float(loans_after["summary"]["total_interest_paid_inr"]) == pytest.approx(1750.0)

    # Cross-farmer isolation on loans
    assert client.delete(f"/api/v1/finance/loans/{loan_id}", headers=h_b).status_code == 403

    # 5. Farm Finance Analytics verification:
    # Total Income = 24000 + 21000 = 45000 (50000 loan NEVER added!)
    # Cash Received = 24000 + 10000 = 34000
    # Pending Receivables = 11000
    # Total Expenses = 3500 + 1500 = 5000
    # Net Profit = 45000 - 5000 = 40000
    fin = client.get("/api/v1/finance/analytics", headers=h_a)
    assert fin.status_code == 200
    fin_body = fin.json()
    assert float(fin_body["total_income_inr"]) == pytest.approx(45000.0)
    assert float(fin_body["received_income_inr"]) == pytest.approx(34000.0)
    assert float(fin_body["pending_receivables_inr"]) == pytest.approx(11000.0)
    assert float(fin_body["total_expenses_inr"]) == pytest.approx(5000.0)
    assert float(fin_body["net_profit_loss_inr"]) == pytest.approx(40000.0)
    assert float(fin_body["loan_summary"]["total_outstanding_principal_inr"]) == pytest.approx(35000.0)

    crop_pnl = {c["crop_name"]: c for c in fin_body["crop_wise_profitability"]}
    assert float(crop_pnl["Paddy"]["net_profit_loss_inr"]) == pytest.approx(20500.0)  # 24000 - 3500
    assert float(crop_pnl["Ragi"]["net_profit_loss_inr"]) == pytest.approx(19500.0)   # 21000 - 1500

    # Season filter check (Rabi only -> Ragi 21000 income - 1500 expense = 19500)
    rabi_fin = client.get("/api/v1/finance/analytics?season=Rabi", headers=h_a).json()
    assert float(rabi_fin["total_income_inr"]) == pytest.approx(21000.0)
    assert float(rabi_fin["total_expenses_inr"]) == pytest.approx(1500.0)

    # 6. Farm Reports consistency across all 7 types + CSV & PDF export
    for rtype in (
        "overall_financial",
        "income_expense",
        "monthly_pnl",
        "crop_profitability",
        "expense_category",
        "crop_sales",
        "harvest_income",
    ):
        rep = client.get(f"/api/v1/reports/generate?report_type={rtype}", headers=h_a)
        assert rep.status_code == 200
        rj = rep.json()
        assert rj["has_data"] is True
        assert float(rj["summary"]["total_income_inr"]) == pytest.approx(45000.0)
        assert float(rj["summary"]["total_expenses_inr"]) == pytest.approx(5000.0)
        assert float(rj["summary"]["net_profit_loss_inr"]) == pytest.approx(40000.0)

    csv_resp = client.get("/api/v1/reports/export/csv?report_type=crop_profitability", headers=h_a)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "Crop-Wise Profitability Report" in csv_resp.text
    assert "40000.00" in csv_resp.text

    pdf_resp = client.get("/api/v1/reports/export/pdf?report_type=overall_financial", headers=h_a)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-1.4")
    assert b"%%EOF" in pdf_resp.content

    # 7. Editing an expense immediately updates Farm Finance & Farm Reports
    client.put(
        f"/api/v1/finance/expenses/{e2.json()['id']}",
        headers=h_a,
        json={
            "farm_id": modules_env["farm_a"],
            "crop_id": modules_env["crop_ragi"],
            "title": "Updated Storage",
            "category": "storage",
            "season": "Rabi",
            "description": "Updated storage & transport cost",
            "amount_inr": 2500,
            "expense_date": "2026-10-20",
        },
    )
    updated_rep = client.get("/api/v1/reports/generate?report_type=overall_financial", headers=h_a).json()
    assert float(updated_rep["summary"]["total_expenses_inr"]) == pytest.approx(6000.0)
    assert float(updated_rep["summary"]["net_profit_loss_inr"]) == pytest.approx(39000.0)


def test_expert_connect_workflow_rbac_and_attachments(modules_env) -> None:
    """Verify honest empty directory, expert approval workflow, consultation submission, attachments, and strict RBAC."""
    h_a = modules_env["headers_a"]
    h_b = modules_env["headers_b"]
    h_exp = modules_env["headers_expert"]
    h_adm = modules_env["headers_admin"]

    # 1. Directory starts empty honestly (never fabricates experts)
    dir_empty = client.get("/api/v1/experts")
    assert dir_empty.status_code == 200
    assert dir_empty.json()["total"] == 0
    assert "No verified agricultural experts" in dir_empty.json()["empty_message"]

    # 2. Specialist applies -> starts pending, NOT listed in public directory yet
    apply_res = client.post(
        "/api/v1/experts/apply",
        headers=h_exp,
        json={
            "full_name": "Dr. Kavitha Rao",
            "specialization": "Crop disease management",
            "experience_years": 11,
            "qualifications": "Ph.D. Plant Pathology, UAS Bengaluru",
            "location": "Mandya KVK",
            "consultation_method": "hybrid",
            "bio": "Field plant pathologist specializing in paddy & vegetable diseases.",
        },
    )
    assert apply_res.status_code == 201
    expert_id = apply_res.json()["id"]
    assert apply_res.json()["approval_status"] == "pending"
    assert apply_res.json()["qualifications_verified"] is False
    assert client.get("/api/v1/experts").json()["total"] == 0

    # Non-admin cannot approve an expert
    assert (
        client.patch(
            f"/api/v1/experts/admin/{expert_id}/approval",
            headers=h_a,
            json={"approval_status": "approved", "qualifications_verified": True},
        ).status_code
        == 403
    )

    # Admin approves and verifies qualifications
    approved = client.patch(
        f"/api/v1/experts/admin/{expert_id}/approval",
        headers=h_adm,
        json={"approval_status": "approved", "qualifications_verified": True},
    )
    assert approved.status_code == 200
    assert approved.json()["approval_status"] == "approved"
    assert approved.json()["qualifications_verified"] is True

    # Directory now shows verified expert
    dir_now = client.get("/api/v1/experts?specialization=Crop%20disease%20management").json()
    assert dir_now["total"] == 1
    assert dir_now["items"][0]["full_name"] == "Dr. Kavitha Rao"

    # 3. Farmer submits consultation request (general queue + photo attachment)
    req_res = client.post(
        "/api/v1/experts/consultations",
        headers=h_a,
        data={
            "specialization": "Crop disease management",
            "title": "Blast lesions on Kharif Paddy",
            "problem_description": "Spindle-shaped lesions with grey centers appearing on young leaves after rain.",
            "preferred_method": "online",
            "farm_id": modules_env["farm_a"],
            "crop_id": modules_env["crop_paddy"],
        },
        files={"file": ("paddy_leaf.png", _png_bytes(), "image/png")},
    )
    assert req_res.status_code == 201
    req_body = req_res.json()
    req_id = req_body["id"]
    assert req_body["status"] == "pending_assignment"
    assert req_body["has_attachment"] is True

    # Privacy checks: Farmer B & un-assigned expert cannot read Farmer A's private request or photo
    assert client.get(f"/api/v1/experts/consultations/{req_id}", headers=h_b).status_code == 403
    assert client.get(f"/api/v1/experts/consultations/{req_id}/attachment", headers=h_b).status_code == 403
    assert client.get(f"/api/v1/experts/consultations/{req_id}", headers=h_exp).status_code == 403

    # 4. Admin assigns request to Dr. Kavitha Rao
    assigned = client.patch(
        f"/api/v1/experts/admin/consultations/{req_id}/assign",
        headers=h_adm,
        json={"expert_id": expert_id},
    )
    assert assigned.status_code == 200
    assert assigned.json()["status"] == "assigned"
    assert assigned.json()["expert_id"] == expert_id

    # Now approved expert sees it in /assigned and can view attachment
    exp_list = client.get("/api/v1/experts/assigned", headers=h_exp)
    assert exp_list.status_code == 200
    assert exp_list.json()["total"] == 1
    assert client.get(f"/api/v1/experts/consultations/{req_id}/attachment", headers=h_exp).status_code == 200

    # Farmer cannot self-mark consultation as answered
    assert (
        client.patch(
            f"/api/v1/experts/consultations/{req_id}/status",
            headers=h_a,
            json={"status": "answered"},
        ).status_code
        == 403
    )

    # Assigned expert posts response + recommendations -> status moves to 'answered'
    reply = client.post(
        f"/api/v1/experts/consultations/{req_id}/respond",
        headers=h_exp,
        json={
            "message": "Symptoms are consistent with Rice Blast. Inspect surrounding bunds and avoid excess nitrogen top-dressing.",
            "recommendations": "Drain standing water temporarily and consult Mandya KVK for registered fungicide label dosage.",
            "next_status": "answered",
        },
    )
    assert reply.status_code == 200
    assert reply.json()["status"] == "answered"
    assert len(reply.json()["responses"]) == 1

    # Farmer sees answered response and closes request
    closed = client.patch(
        f"/api/v1/experts/consultations/{req_id}/status",
        headers=h_a,
        json={"status": "closed"},
    )
    assert closed.status_code == 200
    assert closed.json()["status"] == "closed"

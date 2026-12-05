import io
import uuid
from calendar import monthrange
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import AuthenticatedUser
from app.models.crop import Crop
from app.models.farm import Farm
from app.models.finance import Expense, Income, Loan, LoanRepayment
from app.repositories.base import UserOwnedRepository
from app.schemas.finance import (
    CropProfitabilityItem,
    ExpenseBreakdownItem,
    ExpenseCreateRequest,
    ExpenseListResponse,
    ExpenseResponse,
    ExpenseUpdateRequest,
    FinanceAnalyticsResponse,
    IncomeCreateRequest,
    IncomeListResponse,
    IncomeResponse,
    IncomeUpdateRequest,
    LoanCreateRequest,
    LoanListResponse,
    LoanPortfolioSummary,
    LoanRepaymentCreateRequest,
    LoanRepaymentResponse,
    LoanResponse,
    LoanUpdateRequest,
    MonthlyFinancePoint,
    RecentFinancialTransaction,
)

MAX_RECEIPT_BYTES = 2 * 1024 * 1024  # 2 MB
TRANSPARENCY_NOTE = (
    "All totals, cash received, receivables, and net operating profit/loss figures are computed in INR "
    "strictly from recorded farm expenses and income entries. Estimated crop yields or unsold harvest "
    "projections are never counted as actual income, pending receivables are excluded from Cash Received, "
    "and agricultural loans are tracked separately from farming income."
)

CATEGORY_LABELS: Dict[str, str] = {
    "seeds": "Seeds",
    "fertilizer": "Fertilizers",
    "fertilizers": "Fertilizers",
    "pesticide": "Pesticides",
    "pesticides": "Pesticides",
    "labor": "Labour",
    "labour": "Labour",
    "machinery": "Machinery",
    "irrigation": "Irrigation",
    "transport": "Transportation",
    "transportation": "Transportation",
    "fuel": "Fuel",
    "land_preparation": "Land Preparation",
    "equipment_maintenance": "Equipment Maintenance",
    "electricity": "Electricity",
    "storage": "Storage",
    "other": "Other Expenses",
}

CATEGORY_GROUPS: Dict[str, str] = {
    "fertilizers": "fertilizer",
    "pesticides": "pesticide",
    "labour": "labor",
    "transportation": "transport",
}


def _canonical_category(cat: str) -> str:
    return CATEGORY_GROUPS.get(cat, cat)


def _category_label(cat: str) -> str:
    return CATEGORY_LABELS.get(cat, cat.replace("_", " ").title())


def _month_keys(ref_date: Optional[date] = None) -> Tuple[str, str]:
    today = ref_date or date.today()
    cur_key = today.strftime("%Y-%m")
    if today.month == 1:
        prev_key = f"{today.year - 1}-12"
    else:
        prev_key = f"{today.year}-{today.month - 1:02d}"
    return cur_key, prev_key


def _resolve_period_bounds(
    from_date: Optional[date],
    to_date: Optional[date],
    month: Optional[int],
    year: Optional[int],
) -> Tuple[Optional[date], Optional[date]]:
    eff_from = from_date
    eff_to = to_date
    if year is not None and month is not None:
        m_start = date(year, month, 1)
        m_end = date(year, month, monthrange(year, month)[1])
        eff_from = max(eff_from, m_start) if eff_from else m_start
        eff_to = min(eff_to, m_end) if eff_to else m_end
    elif year is not None:
        y_start = date(year, 1, 1)
        y_end = date(year, 12, 31)
        eff_from = max(eff_from, y_start) if eff_from else y_start
        eff_to = min(eff_to, y_end) if eff_to else y_end
    return eff_from, eff_to


def _validate_farm_and_crop_ownership(
    user_uuid: uuid.UUID,
    db: Session,
    farm_id: Optional[uuid.UUID],
    crop_id: Optional[uuid.UUID],
) -> Tuple[Optional[Farm], Optional[Crop]]:
    farm: Optional[Farm] = None
    crop: Optional[Crop] = None
    if farm_id is not None:
        farm = UserOwnedRepository(Farm, db).get_owned_or_raise(farm_id, user_uuid)
    if crop_id is not None:
        crop = UserOwnedRepository(Crop, db).get_owned_or_raise(crop_id, user_uuid)
        if farm is None and crop.farm_id is not None:
            farm = db.get(Farm, crop.farm_id)
    return farm, crop


def _lookup_names(
    user_uuid: uuid.UUID, db: Session
) -> Tuple[Dict[uuid.UUID, str], Dict[uuid.UUID, str], Dict[uuid.UUID, str]]:
    farms = list(db.scalars(select(Farm).where(Farm.user_id == user_uuid)).all())
    crops = list(db.scalars(select(Crop).where(Crop.user_id == user_uuid)).all())
    return (
        {f.id: f.name for f in farms},
        {c.id: c.crop_name for c in crops},
        {c.id: c.season for c in crops},
    )


def _serialize_expense(
    exp: Expense,
    farm_names: Dict[uuid.UUID, str],
    crop_names: Dict[uuid.UUID, str],
) -> ExpenseResponse:
    return ExpenseResponse(
        id=exp.id,
        user_id=exp.user_id,
        farm_id=exp.farm_id,
        farm_name=farm_names.get(exp.farm_id) if exp.farm_id else None,
        crop_id=exp.crop_id,
        crop_name=crop_names.get(exp.crop_id) if exp.crop_id else None,
        title=exp.title or exp.description[:80],
        category=exp.category,
        season=exp.season,
        description=exp.description,
        amount_inr=exp.amount_inr,
        expense_date=exp.expense_date,
        payment_mode=exp.payment_mode,
        has_receipt=bool(exp.receipt_data),
        receipt_filename=exp.receipt_filename,
        created_at=exp.created_at,
        updated_at=exp.updated_at,
    )


def _effective_received(inc: Income) -> Decimal:
    status = inc.payment_status or "received"
    if status == "pending":
        return Decimal("0.00")
    if status == "partial":
        val = inc.received_amount_inr if inc.received_amount_inr is not None else Decimal("0.00")
        return min(inc.amount_inr, max(Decimal("0.00"), val)).quantize(Decimal("0.01"))
    return inc.amount_inr.quantize(Decimal("0.01"))


def _serialize_income(
    inc: Income,
    farm_names: Dict[uuid.UUID, str],
    crop_names: Dict[uuid.UUID, str],
) -> IncomeResponse:
    received = _effective_received(inc)
    pending = max(Decimal("0.00"), (inc.amount_inr - received)).quantize(Decimal("0.01"))
    qty = inc.quantity if inc.quantity is not None else inc.quantity_quintals
    rate = inc.price_per_unit_inr if inc.price_per_unit_inr is not None else inc.price_per_quintal_inr
    unit = inc.unit or ("quintal" if inc.quantity_quintals is not None else None)
    resolved_crop_name = crop_names.get(inc.crop_id) if inc.crop_id else inc.crop_name_text

    return IncomeResponse(
        id=inc.id,
        user_id=inc.user_id,
        farm_id=inc.farm_id,
        farm_name=farm_names.get(inc.farm_id) if inc.farm_id else None,
        crop_id=inc.crop_id,
        crop_name=resolved_crop_name,
        crop_name_text=inc.crop_name_text,
        season=inc.season,
        source_type=inc.source_type,
        description=inc.description,
        quantity=qty,
        unit=unit,
        price_per_unit_inr=rate,
        quantity_quintals=inc.quantity_quintals if inc.quantity_quintals is not None else (qty if unit == "quintal" else None),
        price_per_quintal_inr=inc.price_per_quintal_inr if inc.price_per_quintal_inr is not None else (rate if unit == "quintal" else None),
        amount_inr=inc.amount_inr,
        payment_status=inc.payment_status or "received",
        received_amount_inr=received,
        pending_amount_inr=pending,
        payment_mode=inc.payment_mode,
        buyer_or_mandi=inc.buyer_or_mandi,
        income_date=inc.income_date,
        notes=inc.notes,
        created_at=inc.created_at,
        updated_at=inc.updated_at,
    )


def _to_breakdown(
    totals_map: Dict[str, Tuple[str, Decimal]],
    grand_total: Decimal,
) -> List[ExpenseBreakdownItem]:
    items: List[ExpenseBreakdownItem] = []
    for key, (label, amount) in sorted(
        totals_map.items(), key=lambda entry: entry[1][1], reverse=True
    ):
        share = float((amount / grand_total) * 100) if grand_total > 0 else 0.0
        items.append(
            ExpenseBreakdownItem(
                key=key,
                label=label,
                amount_inr=amount.quantize(Decimal("0.01")),
                share_pct=round(share, 1),
            )
        )
    return items


def _fetch_filtered_finance_rows(
    user_uuid: uuid.UUID,
    db: Session,
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    season: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    month: Optional[int] = None,
    year: Optional[int] = None,
) -> Tuple[List[Expense], List[Income], Dict[uuid.UUID, str], Dict[uuid.UUID, str]]:
    _validate_farm_and_crop_ownership(user_uuid, db, farm_id, crop_id)
    eff_from, eff_to = _resolve_period_bounds(from_date, to_date, month, year)

    exp_stmt = select(Expense).where(Expense.user_id == user_uuid)
    inc_stmt = select(Income).where(Income.user_id == user_uuid)

    if farm_id is not None:
        exp_stmt = exp_stmt.where(Expense.farm_id == farm_id)
        inc_stmt = inc_stmt.where(Income.farm_id == farm_id)
    if crop_id is not None:
        exp_stmt = exp_stmt.where(Expense.crop_id == crop_id)
        inc_stmt = inc_stmt.where(Income.crop_id == crop_id)
    if eff_from:
        exp_stmt = exp_stmt.where(Expense.expense_date >= eff_from)
        inc_stmt = inc_stmt.where(Income.income_date >= eff_from)
    if eff_to:
        exp_stmt = exp_stmt.where(Expense.expense_date <= eff_to)
        inc_stmt = inc_stmt.where(Income.income_date <= eff_to)

    exp_stmt = exp_stmt.order_by(Expense.expense_date.desc(), Expense.created_at.desc())
    inc_stmt = inc_stmt.order_by(Income.income_date.desc(), Income.created_at.desc())

    expenses = list(db.scalars(exp_stmt).all())
    incomes = list(db.scalars(inc_stmt).all())
    farm_names, crop_names, crop_seasons = _lookup_names(user_uuid, db)

    if month is not None and year is None:
        expenses = [e for e in expenses if e.expense_date.month == month]
        incomes = [i for i in incomes if i.income_date.month == month]

    if season:
        target_season = season.strip().lower()
        expenses = [
            e
            for e in expenses
            if (e.season or (crop_seasons.get(e.crop_id) if e.crop_id else None) or "").lower() == target_season
        ]
        incomes = [
            i
            for i in incomes
            if (i.season or (crop_seasons.get(i.crop_id) if i.crop_id else None) or "").lower() == target_season
        ]

    return expenses, incomes, farm_names, crop_names


def list_expenses_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    category: Optional[str] = None,
    season: Optional[str] = None,
    search: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    month: Optional[int] = None,
    year: Optional[int] = None,
    offset: int = 0,
    limit: int = 100,
) -> ExpenseListResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    all_rows, _, farm_names, crop_names = _fetch_filtered_finance_rows(
        user_uuid=user_uuid,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
    )

    if category:
        target_canon = _canonical_category(category)
        all_rows = [r for r in all_rows if _canonical_category(r.category) == target_canon]

    if search and search.strip():
        q = search.strip().lower()
        all_rows = [
            r
            for r in all_rows
            if q in (r.title or "").lower()
            or q in r.description.lower()
            or q in _category_label(r.category).lower()
            or q in (crop_names.get(r.crop_id, "") if r.crop_id else "").lower()
            or q in (farm_names.get(r.farm_id, "") if r.farm_id else "").lower()
        ]

    total_amount = sum((r.amount_inr for r in all_rows), Decimal("0.00")).quantize(Decimal("0.01"))
    cur_month, prev_month = _month_keys()
    cur_month_amt = Decimal("0.00")
    prev_month_amt = Decimal("0.00")
    by_category: Dict[str, Tuple[str, Decimal]] = {}
    by_crop: Dict[str, Tuple[str, Decimal]] = {}
    monthly_exp: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

    for e in all_rows:
        m_key = e.expense_date.strftime("%Y-%m")
        monthly_exp[m_key] += e.amount_inr
        if m_key == cur_month:
            cur_month_amt += e.amount_inr
        elif m_key == prev_month:
            prev_month_amt += e.amount_inr

        canon = _canonical_category(e.category)
        c_lbl = _category_label(canon)
        by_category[canon] = (c_lbl, by_category.get(canon, (c_lbl, Decimal("0.00")))[1] + e.amount_inr)

        crop_key = (crop_names.get(e.crop_id, "").strip().lower() if e.crop_id else "") or "unassigned"
        crop_lbl = (crop_names.get(e.crop_id) if e.crop_id else None) or "General / Unassigned"
        by_crop[crop_key] = (crop_lbl, by_crop.get(crop_key, (crop_lbl, Decimal("0.00")))[1] + e.amount_inr)

    monthly_trends = [
        MonthlyFinancePoint(
            month=m,
            expenses_inr=monthly_exp[m].quantize(Decimal("0.01")),
            income_inr=Decimal("0.00"),
            received_income_inr=Decimal("0.00"),
            net_inr=(-monthly_exp[m]).quantize(Decimal("0.01")),
        )
        for m in sorted(monthly_exp.keys())
    ]

    page_rows = all_rows[offset : offset + limit]
    items = [_serialize_expense(r, farm_names, crop_names) for r in page_rows]
    return ExpenseListResponse(
        items=items,
        total=len(all_rows),
        total_amount_inr=total_amount,
        current_month_inr=cur_month_amt.quantize(Decimal("0.01")),
        previous_month_inr=prev_month_amt.quantize(Decimal("0.01")),
        by_category=_to_breakdown(by_category, total_amount),
        by_crop=_to_breakdown(by_crop, total_amount),
        monthly_trends=monthly_trends,
    )


def create_expense_for_user(
    current_user: AuthenticatedUser,
    payload: ExpenseCreateRequest,
    db: Session,
) -> ExpenseResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    farm, crop = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, payload.crop_id)

    resolved_farm_id = payload.farm_id or (farm.id if farm else None)
    resolved_season = payload.season or (crop.season if crop else None)
    expense = Expense(
        user_id=user_uuid,
        farm_id=resolved_farm_id,
        crop_id=payload.crop_id,
        title=payload.title or payload.description[:80],
        category=payload.category,
        season=resolved_season,
        description=payload.description,
        amount_inr=payload.amount_inr,
        expense_date=payload.expense_date,
        payment_mode=payload.payment_mode,
    )
    created = UserOwnedRepository(Expense, db).create(expense)
    farm_names, crop_names, _ = _lookup_names(user_uuid, db)
    return _serialize_expense(created, farm_names, crop_names)


def update_expense_for_user(
    expense_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: ExpenseUpdateRequest,
    db: Session,
) -> ExpenseResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    expense = UserOwnedRepository(Expense, db).get_owned_or_raise(expense_id, user_uuid)
    farm, crop = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, payload.crop_id)

    expense.farm_id = payload.farm_id or (farm.id if farm else None)
    expense.crop_id = payload.crop_id
    expense.title = payload.title or payload.description[:80]
    expense.category = payload.category
    expense.season = payload.season or (crop.season if crop else None)
    expense.description = payload.description
    expense.amount_inr = payload.amount_inr
    expense.expense_date = payload.expense_date
    expense.payment_mode = payload.payment_mode

    db.commit()
    db.refresh(expense)
    farm_names, crop_names, _ = _lookup_names(user_uuid, db)
    return _serialize_expense(expense, farm_names, crop_names)


def attach_expense_receipt_for_user(
    expense_id: uuid.UUID,
    current_user: AuthenticatedUser,
    filename: str,
    raw_bytes: bytes,
    db: Session,
) -> ExpenseResponse:
    """Validate and attach an optional JPEG/PNG/WEBP/PDF receipt <= 2 MB."""
    if not raw_bytes:
        raise AppError("Uploaded receipt file is empty", status_code=422, code="validation_error")
    if len(raw_bytes) > MAX_RECEIPT_BYTES:
        raise AppError("Receipt exceeds maximum allowed size of 2 MB", status_code=422, code="validation_error")

    mime_type: Optional[str] = None
    if raw_bytes.startswith(b"%PDF-"):
        mime_type = "application/pdf"
    else:
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                fmt = (img.format or "").upper()
                img.verify()
            if fmt in {"JPEG", "PNG", "WEBP"}:
                mime_type = f"image/{fmt.lower()}"
        except (UnidentifiedImageError, OSError, ValueError):
            mime_type = None

    if mime_type is None:
        raise AppError(
            "Receipt must be a valid JPEG, PNG, WEBP image or PDF document",
            status_code=422,
            code="validation_error",
        )

    user_uuid = uuid.UUID(current_user.user_id)
    expense = UserOwnedRepository(Expense, db).get_owned_or_raise(expense_id, user_uuid)
    expense.receipt_filename = Path(filename or "receipt").name[:120]
    expense.receipt_mime_type = mime_type
    expense.receipt_data = raw_bytes
    db.commit()
    db.refresh(expense)
    farm_names, crop_names, _ = _lookup_names(user_uuid, db)
    return _serialize_expense(expense, farm_names, crop_names)


def get_expense_receipt_for_user(
    expense_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> Tuple[str, str, bytes]:
    user_uuid = uuid.UUID(current_user.user_id)
    expense = UserOwnedRepository(Expense, db).get_owned_or_raise(expense_id, user_uuid)
    if not expense.receipt_data or not expense.receipt_mime_type:
        raise AppError("No receipt attachment found for this expense", status_code=404, code="not_found")
    return (
        expense.receipt_filename or "receipt",
        expense.receipt_mime_type,
        expense.receipt_data,
    )


def delete_expense_for_user(
    expense_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    UserOwnedRepository(Expense, db).delete_for_user(
        expense_id, uuid.UUID(current_user.user_id)
    )


def list_income_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    source_type: Optional[str] = None,
    payment_status: Optional[str] = None,
    season: Optional[str] = None,
    search: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    month: Optional[int] = None,
    year: Optional[int] = None,
    offset: int = 0,
    limit: int = 100,
) -> IncomeListResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    _, all_rows, farm_names, crop_names = _fetch_filtered_finance_rows(
        user_uuid=user_uuid,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
    )

    if source_type:
        all_rows = [r for r in all_rows if r.source_type == source_type]
    if payment_status:
        all_rows = [r for r in all_rows if (r.payment_status or "received") == payment_status]

    if search and search.strip():
        q = search.strip().lower()
        all_rows = [
            r
            for r in all_rows
            if q in r.description.lower()
            or q in (r.buyer_or_mandi or "").lower()
            or q in (r.notes or "").lower()
            or q in ((crop_names.get(r.crop_id) if r.crop_id else r.crop_name_text) or "").lower()
            or q in (farm_names.get(r.farm_id, "") if r.farm_id else "").lower()
        ]

    total_amount = sum((r.amount_inr for r in all_rows), Decimal("0.00")).quantize(Decimal("0.01"))
    received_total = sum((_effective_received(r) for r in all_rows), Decimal("0.00")).quantize(Decimal("0.01"))
    pending_total = max(Decimal("0.00"), (total_amount - received_total)).quantize(Decimal("0.01"))

    cur_month, _ = _month_keys()
    cur_month_amt = Decimal("0.00")
    by_crop: Dict[str, Tuple[str, Decimal]] = {}
    monthly_inc: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    monthly_rec: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

    for r in all_rows:
        m_key = r.income_date.strftime("%Y-%m")
        monthly_inc[m_key] += r.amount_inr
        monthly_rec[m_key] += _effective_received(r)
        if m_key == cur_month:
            cur_month_amt += r.amount_inr

        c_lbl = (crop_names.get(r.crop_id) if r.crop_id else None) or r.crop_name_text or "Other / Unassigned"
        c_key = c_lbl.strip().lower()
        by_crop[c_key] = (c_lbl, by_crop.get(c_key, (c_lbl, Decimal("0.00")))[1] + r.amount_inr)

    monthly_trends = [
        MonthlyFinancePoint(
            month=m,
            expenses_inr=Decimal("0.00"),
            income_inr=monthly_inc[m].quantize(Decimal("0.01")),
            received_income_inr=monthly_rec[m].quantize(Decimal("0.01")),
            net_inr=monthly_inc[m].quantize(Decimal("0.01")),
        )
        for m in sorted(monthly_inc.keys())
    ]

    page_rows = all_rows[offset : offset + limit]
    items = [_serialize_income(r, farm_names, crop_names) for r in page_rows]
    return IncomeListResponse(
        items=items,
        total=len(all_rows),
        total_amount_inr=total_amount,
        received_amount_inr=received_total,
        pending_amount_inr=pending_total,
        current_month_inr=cur_month_amt.quantize(Decimal("0.01")),
        by_crop=_to_breakdown(by_crop, total_amount),
        monthly_trends=monthly_trends,
    )


def _sync_income_fields(inc: Income, payload: IncomeCreateRequest, resolved_farm_id: Optional[uuid.UUID], crop: Optional[Crop]) -> None:
    qty = payload.quantity if payload.quantity is not None else payload.quantity_quintals
    rate = payload.price_per_unit_inr if payload.price_per_unit_inr is not None else payload.price_per_quintal_inr
    unit = payload.unit or ("quintal" if payload.quantity_quintals is not None else None)

    inc.farm_id = resolved_farm_id
    inc.crop_id = payload.crop_id
    inc.crop_name_text = payload.crop_name_text or (crop.crop_name if crop else None)
    inc.season = payload.season or (crop.season if crop else None)
    inc.source_type = payload.source_type
    inc.description = payload.description
    inc.quantity = qty
    inc.unit = unit
    inc.price_per_unit_inr = rate
    inc.quantity_quintals = qty if unit in (None, "quintal") else payload.quantity_quintals
    inc.price_per_quintal_inr = rate if unit in (None, "quintal") else payload.price_per_quintal_inr
    assert payload.amount_inr is not None
    inc.amount_inr = payload.amount_inr
    inc.payment_status = payload.payment_status
    inc.received_amount_inr = payload.received_amount_inr
    inc.payment_mode = payload.payment_mode
    inc.buyer_or_mandi = payload.buyer_or_mandi
    inc.income_date = payload.income_date
    inc.notes = payload.notes


def create_income_for_user(
    current_user: AuthenticatedUser,
    payload: IncomeCreateRequest,
    db: Session,
) -> IncomeResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    farm, crop = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, payload.crop_id)
    resolved_farm_id = payload.farm_id or (farm.id if farm else None)
    inc = Income(user_id=user_uuid, source_type=payload.source_type, description=payload.description, amount_inr=payload.amount_inr, income_date=payload.income_date)
    _sync_income_fields(inc, payload, resolved_farm_id, crop)
    created = UserOwnedRepository(Income, db).create(inc)
    farm_names, crop_names, _ = _lookup_names(user_uuid, db)
    return _serialize_income(created, farm_names, crop_names)


def update_income_for_user(
    income_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: IncomeUpdateRequest,
    db: Session,
) -> IncomeResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    inc = UserOwnedRepository(Income, db).get_owned_or_raise(income_id, user_uuid)
    farm, crop = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, payload.crop_id)
    resolved_farm_id = payload.farm_id or (farm.id if farm else None)
    _sync_income_fields(inc, payload, resolved_farm_id, crop)

    db.commit()
    db.refresh(inc)
    farm_names, crop_names, _ = _lookup_names(user_uuid, db)
    return _serialize_income(inc, farm_names, crop_names)


def delete_income_for_user(
    income_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    UserOwnedRepository(Income, db).delete_for_user(
        income_id, uuid.UUID(current_user.user_id)
    )


# ---------------------------------------------------------------------------
# Loans & Repayments (strictly isolated from farm operating income)
# ---------------------------------------------------------------------------
def _serialize_loan(loan: Loan, farm_names: Dict[uuid.UUID, str]) -> LoanResponse:
    return LoanResponse(
        id=loan.id,
        user_id=loan.user_id,
        farm_id=loan.farm_id,
        farm_name=farm_names.get(loan.farm_id) if loan.farm_id else None,
        lender_name=loan.lender_name,
        loan_purpose=loan.loan_purpose,
        principal_amount_inr=loan.principal_amount_inr,
        interest_rate_pct=loan.interest_rate_pct,
        loan_date=loan.loan_date,
        repayment_schedule=loan.repayment_schedule,
        amount_repaid_inr=loan.amount_repaid_inr,
        interest_paid_inr=loan.interest_paid_inr,
        outstanding_principal_inr=loan.outstanding_principal_inr,
        status=loan.status,
        notes=loan.notes,
        created_at=loan.created_at,
        updated_at=loan.updated_at,
    )


def _summarize_loans(loans: List[Loan]) -> LoanPortfolioSummary:
    if not loans:
        return LoanPortfolioSummary()
    return LoanPortfolioSummary(
        total_loans_count=len(loans),
        active_loans_count=sum(1 for l in loans if l.status == "active"),
        total_principal_inr=sum((l.principal_amount_inr for l in loans), Decimal("0.00")).quantize(Decimal("0.01")),
        total_principal_repaid_inr=sum((l.amount_repaid_inr for l in loans), Decimal("0.00")).quantize(Decimal("0.01")),
        total_interest_paid_inr=sum((l.interest_paid_inr for l in loans), Decimal("0.00")).quantize(Decimal("0.01")),
        total_outstanding_principal_inr=sum((l.outstanding_principal_inr for l in loans), Decimal("0.00")).quantize(Decimal("0.01")),
    )


def list_loans_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    farm_id: Optional[uuid.UUID] = None,
) -> LoanListResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    _validate_farm_and_crop_ownership(user_uuid, db, farm_id, None)
    stmt = select(Loan).where(Loan.user_id == user_uuid)
    if farm_id is not None:
        stmt = stmt.where(Loan.farm_id == farm_id)
    stmt = stmt.order_by(Loan.loan_date.desc(), Loan.created_at.desc())
    rows = list(db.scalars(stmt).all())
    farm_names, _, _ = _lookup_names(user_uuid, db)
    return LoanListResponse(
        items=[_serialize_loan(r, farm_names) for r in rows],
        summary=_summarize_loans(rows),
    )


def create_loan_for_user(
    current_user: AuthenticatedUser,
    payload: LoanCreateRequest,
    db: Session,
) -> LoanResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    farm, _ = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, None)
    outstanding = (payload.principal_amount_inr - payload.amount_repaid_inr).quantize(Decimal("0.01"))
    loan_status = "closed" if outstanding <= Decimal("0.00") else "active"
    loan = Loan(
        user_id=user_uuid,
        farm_id=payload.farm_id or (farm.id if farm else None),
        lender_name=payload.lender_name,
        loan_purpose=payload.loan_purpose,
        principal_amount_inr=payload.principal_amount_inr,
        interest_rate_pct=payload.interest_rate_pct,
        loan_date=payload.loan_date,
        repayment_schedule=payload.repayment_schedule,
        amount_repaid_inr=payload.amount_repaid_inr,
        interest_paid_inr=payload.interest_paid_inr,
        outstanding_principal_inr=outstanding,
        status=loan_status,
        notes=payload.notes,
    )
    created = UserOwnedRepository(Loan, db).create(loan)
    farm_names, _, _ = _lookup_names(user_uuid, db)
    return _serialize_loan(created, farm_names)


def update_loan_for_user(
    loan_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: LoanUpdateRequest,
    db: Session,
) -> LoanResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    loan = UserOwnedRepository(Loan, db).get_owned_or_raise(loan_id, user_uuid)
    farm, _ = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, None)
    loan.farm_id = payload.farm_id or (farm.id if farm else None)
    loan.lender_name = payload.lender_name
    loan.loan_purpose = payload.loan_purpose
    loan.interest_rate_pct = payload.interest_rate_pct
    loan.loan_date = payload.loan_date
    loan.repayment_schedule = payload.repayment_schedule
    loan.notes = payload.notes
    db.commit()
    db.refresh(loan)
    farm_names, _, _ = _lookup_names(user_uuid, db)
    return _serialize_loan(loan, farm_names)


def delete_loan_for_user(
    loan_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    UserOwnedRepository(Loan, db).delete_for_user(loan_id, uuid.UUID(current_user.user_id))


def list_loan_repayments_for_user(
    loan_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> List[LoanRepaymentResponse]:
    user_uuid = uuid.UUID(current_user.user_id)
    UserOwnedRepository(Loan, db).get_owned_or_raise(loan_id, user_uuid)
    stmt = (
        select(LoanRepayment)
        .where(LoanRepayment.loan_id == loan_id, LoanRepayment.user_id == user_uuid)
        .order_by(LoanRepayment.payment_date.desc(), LoanRepayment.created_at.desc())
    )
    rows = list(db.scalars(stmt).all())
    return [
        LoanRepaymentResponse(
            id=r.id,
            loan_id=r.loan_id,
            payment_date=r.payment_date,
            principal_paid_inr=r.principal_paid_inr,
            interest_paid_inr=r.interest_paid_inr,
            payment_mode=r.payment_mode,
            notes=r.notes,
            created_at=r.created_at,
        )
        for r in rows
    ]


def record_loan_repayment_for_user(
    loan_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: LoanRepaymentCreateRequest,
    db: Session,
) -> LoanRepaymentResponse:
    """Atomically record a loan repayment and update remaining principal balance."""
    user_uuid = uuid.UUID(current_user.user_id)
    loan = UserOwnedRepository(Loan, db).get_owned_or_raise(loan_id, user_uuid)

    if payload.principal_paid_inr > loan.outstanding_principal_inr:
        raise AppError(
            f"Principal payment ({payload.principal_paid_inr}) exceeds outstanding principal ({loan.outstanding_principal_inr})",
            status_code=422,
            code="validation_error",
        )

    repayment = LoanRepayment(
        loan_id=loan.id,
        user_id=user_uuid,
        payment_date=payload.payment_date,
        principal_paid_inr=payload.principal_paid_inr,
        interest_paid_inr=payload.interest_paid_inr,
        payment_mode=payload.payment_mode,
        notes=payload.notes,
    )
    db.add(repayment)

    loan.amount_repaid_inr = (loan.amount_repaid_inr + payload.principal_paid_inr).quantize(Decimal("0.01"))
    loan.interest_paid_inr = (loan.interest_paid_inr + payload.interest_paid_inr).quantize(Decimal("0.01"))
    loan.outstanding_principal_inr = max(
        Decimal("0.00"),
        (loan.outstanding_principal_inr - payload.principal_paid_inr).quantize(Decimal("0.01")),
    )
    if loan.outstanding_principal_inr == Decimal("0.00"):
        loan.status = "closed"

    db.commit()
    db.refresh(repayment)
    return LoanRepaymentResponse(
        id=repayment.id,
        loan_id=repayment.loan_id,
        payment_date=repayment.payment_date,
        principal_paid_inr=repayment.principal_paid_inr,
        interest_paid_inr=repayment.interest_paid_inr,
        payment_mode=repayment.payment_mode,
        notes=repayment.notes,
        created_at=repayment.created_at,
    )


# ---------------------------------------------------------------------------
# Centralized Financial Analytics (shared by Farm Finance & Farm Reports)
# ---------------------------------------------------------------------------
def get_finance_analytics(
    current_user: AuthenticatedUser,
    db: Session,
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    season: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    month: Optional[int] = None,
    year: Optional[int] = None,
) -> FinanceAnalyticsResponse:
    """Single source of truth for INR expenses, income, cash vs receivables, crop P&L, and loan separation."""
    user_uuid = uuid.UUID(current_user.user_id)
    expenses, incomes, farm_names, crop_names = _fetch_filtered_finance_rows(
        user_uuid=user_uuid,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
    )

    loan_stmt = select(Loan).where(Loan.user_id == user_uuid)
    if farm_id is not None:
        loan_stmt = loan_stmt.where(Loan.farm_id == farm_id)
    loans = list(db.scalars(loan_stmt).all())

    total_expenses = sum((e.amount_inr for e in expenses), Decimal("0.00")).quantize(Decimal("0.01"))
    total_income = sum((i.amount_inr for i in incomes), Decimal("0.00")).quantize(Decimal("0.01"))
    received_income = sum((_effective_received(i) for i in incomes), Decimal("0.00")).quantize(Decimal("0.01"))
    pending_receivables = max(Decimal("0.00"), (total_income - received_income)).quantize(Decimal("0.01"))
    net = (total_income - total_expenses).quantize(Decimal("0.01"))
    profit_status = "profit" if net > 0 else ("loss" if net < 0 else "breakeven")

    cur_month, prev_month = _month_keys()
    cur_month_exp = Decimal("0.00")
    prev_month_exp = Decimal("0.00")
    cur_month_inc = Decimal("0.00")

    by_category: Dict[str, Tuple[str, Decimal]] = {}
    by_crop: Dict[str, Tuple[str, Decimal]] = {}
    by_farm: Dict[str, Tuple[str, Decimal]] = {}
    monthly_exp: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    monthly_inc: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    monthly_rec: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

    # Unified crop-wise accumulator combining income & expenses by crop
    crop_pnl: Dict[str, Dict[str, Decimal]] = defaultdict(
        lambda: {
            "income": Decimal("0.00"),
            "received": Decimal("0.00"),
            "pending": Decimal("0.00"),
            "expenses": Decimal("0.00"),
        }
    )
    crop_display_names: Dict[str, str] = {}

    for e in expenses:
        canon_cat = _canonical_category(e.category)
        cat_label = _category_label(canon_cat)
        by_category[canon_cat] = (cat_label, by_category.get(canon_cat, (cat_label, Decimal("0.00")))[1] + e.amount_inr)

        c_lbl = (crop_names.get(e.crop_id) if e.crop_id else None) or "General / Unassigned"
        c_key = c_lbl.strip().lower()
        crop_display_names.setdefault(c_key, c_lbl)
        by_crop[c_key] = (c_lbl, by_crop.get(c_key, (c_lbl, Decimal("0.00")))[1] + e.amount_inr)
        crop_pnl[c_key]["expenses"] += e.amount_inr

        f_key = str(e.farm_id) if e.farm_id else "unassigned"
        f_label = farm_names.get(e.farm_id, "General / Unassigned") if e.farm_id else "General / Unassigned"
        by_farm[f_key] = (f_label, by_farm.get(f_key, (f_label, Decimal("0.00")))[1] + e.amount_inr)

        month_key = e.expense_date.strftime("%Y-%m")
        monthly_exp[month_key] += e.amount_inr
        if month_key == cur_month:
            cur_month_exp += e.amount_inr
        elif month_key == prev_month:
            prev_month_exp += e.amount_inr

    for inc in incomes:
        rec = _effective_received(inc)
        pend = max(Decimal("0.00"), inc.amount_inr - rec)
        month_key = inc.income_date.strftime("%Y-%m")
        monthly_inc[month_key] += inc.amount_inr
        monthly_rec[month_key] += rec
        if month_key == cur_month:
            cur_month_inc += inc.amount_inr

        c_lbl = (crop_names.get(inc.crop_id) if inc.crop_id else None) or inc.crop_name_text or "General / Unassigned"
        c_key = c_lbl.strip().lower()
        crop_display_names.setdefault(c_key, c_lbl)
        crop_pnl[c_key]["income"] += inc.amount_inr
        crop_pnl[c_key]["received"] += rec
        crop_pnl[c_key]["pending"] += pend

    all_months = sorted(set(monthly_exp.keys()) | set(monthly_inc.keys()))
    monthly_trends = [
        MonthlyFinancePoint(
            month=m,
            expenses_inr=monthly_exp[m].quantize(Decimal("0.01")),
            income_inr=monthly_inc[m].quantize(Decimal("0.01")),
            received_income_inr=monthly_rec[m].quantize(Decimal("0.01")),
            net_inr=(monthly_inc[m] - monthly_exp[m]).quantize(Decimal("0.01")),
        )
        for m in all_months
    ]

    crop_profitability: List[CropProfitabilityItem] = []
    for c_key, totals in crop_pnl.items():
        c_inc = totals["income"].quantize(Decimal("0.01"))
        c_rec = totals["received"].quantize(Decimal("0.01"))
        c_pend = totals["pending"].quantize(Decimal("0.01"))
        c_exp = totals["expenses"].quantize(Decimal("0.01"))
        c_net = (c_inc - c_exp).quantize(Decimal("0.01"))
        crop_profitability.append(
            CropProfitabilityItem(
                crop_key=c_key,
                crop_name=crop_display_names.get(c_key, c_key.title()),
                total_income_inr=c_inc,
                received_income_inr=c_rec,
                pending_income_inr=c_pend,
                total_expenses_inr=c_exp,
                net_profit_loss_inr=c_net,
                profit_status="profit" if c_net > 0 else ("loss" if c_net < 0 else "breakeven"),
            )
        )
    crop_profitability.sort(key=lambda item: (item.total_income_inr + item.total_expenses_inr), reverse=True)

    recent_feed: List[RecentFinancialTransaction] = []
    for e in expenses:
        recent_feed.append(
            RecentFinancialTransaction(
                id=e.id,
                transaction_type="expense",
                title=e.title or e.description,
                category_or_source=_category_label(e.category),
                crop_name=crop_names.get(e.crop_id) if e.crop_id else None,
                farm_name=farm_names.get(e.farm_id) if e.farm_id else None,
                season=e.season,
                amount_inr=e.amount_inr.quantize(Decimal("0.01")),
                payment_status=None,
                payment_mode=e.payment_mode,
                transaction_date=e.expense_date,
            )
        )
    for inc in incomes:
        recent_feed.append(
            RecentFinancialTransaction(
                id=inc.id,
                transaction_type="income",
                title=inc.description,
                category_or_source=inc.source_type.replace("_", " ").title(),
                crop_name=(crop_names.get(inc.crop_id) if inc.crop_id else None) or inc.crop_name_text,
                farm_name=farm_names.get(inc.farm_id) if inc.farm_id else None,
                season=inc.season,
                amount_inr=inc.amount_inr.quantize(Decimal("0.01")),
                payment_status=inc.payment_status or "received",
                payment_mode=inc.payment_mode,
                transaction_date=inc.income_date,
            )
        )
    recent_feed.sort(key=lambda tx: tx.transaction_date, reverse=True)

    return FinanceAnalyticsResponse(
        total_expenses_inr=total_expenses,
        total_income_inr=total_income,
        received_income_inr=received_income,
        pending_receivables_inr=pending_receivables,
        net_profit_loss_inr=net,
        profit_status=profit_status,
        current_month_expenses_inr=cur_month_exp.quantize(Decimal("0.01")),
        previous_month_expenses_inr=prev_month_exp.quantize(Decimal("0.01")),
        current_month_income_inr=cur_month_inc.quantize(Decimal("0.01")),
        expenses_by_category=_to_breakdown(by_category, total_expenses),
        crop_wise_expenses=_to_breakdown(by_crop, total_expenses),
        farm_wise_expenses=_to_breakdown(by_farm, total_expenses),
        crop_wise_profitability=crop_profitability,
        monthly_trends=monthly_trends,
        recent_transactions=recent_feed[:15],
        loan_summary=_summarize_loans(loans),
        transparency_note=TRANSPARENCY_NOTE,
    )

import uuid
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import AuthenticatedUser
from app.models.crop import Crop
from app.models.farm import Farm
from app.models.finance import Expense, Income
from app.repositories.base import UserOwnedRepository
from app.schemas.finance import (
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
    MonthlyFinancePoint,
)

TRANSPARENCY_NOTE = (
    "All totals, breakdowns, and net profit/loss figures are computed in INR strictly from "
    "recorded actual expenses and realized income entries. Estimated crop yields or unsold "
    "harvest projections are never counted as actual income."
)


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
) -> Tuple[Dict[uuid.UUID, str], Dict[uuid.UUID, str]]:
    farms = list(db.scalars(select(Farm).where(Farm.user_id == user_uuid)).all())
    crops = list(db.scalars(select(Crop).where(Crop.user_id == user_uuid)).all())
    return {f.id: f.name for f in farms}, {c.id: c.crop_name for c in crops}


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
        category=exp.category,
        description=exp.description,
        amount_inr=exp.amount_inr,
        expense_date=exp.expense_date,
        payment_mode=exp.payment_mode,
        created_at=exp.created_at,
        updated_at=exp.updated_at,
    )


def _serialize_income(
    inc: Income,
    farm_names: Dict[uuid.UUID, str],
    crop_names: Dict[uuid.UUID, str],
) -> IncomeResponse:
    return IncomeResponse(
        id=inc.id,
        user_id=inc.user_id,
        farm_id=inc.farm_id,
        farm_name=farm_names.get(inc.farm_id) if inc.farm_id else None,
        crop_id=inc.crop_id,
        crop_name=crop_names.get(inc.crop_id) if inc.crop_id else None,
        source_type=inc.source_type,
        description=inc.description,
        quantity_quintals=inc.quantity_quintals,
        price_per_quintal_inr=inc.price_per_quintal_inr,
        amount_inr=inc.amount_inr,
        buyer_or_mandi=inc.buyer_or_mandi,
        income_date=inc.income_date,
        created_at=inc.created_at,
        updated_at=inc.updated_at,
    )


def list_expenses_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    category: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    offset: int = 0,
    limit: int = 100,
) -> ExpenseListResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    _validate_farm_and_crop_ownership(user_uuid, db, farm_id, crop_id)

    stmt = select(Expense).where(Expense.user_id == user_uuid)
    if farm_id is not None:
        stmt = stmt.where(Expense.farm_id == farm_id)
    if crop_id is not None:
        stmt = stmt.where(Expense.crop_id == crop_id)
    if category:
        stmt = stmt.where(Expense.category == category)
    if from_date:
        stmt = stmt.where(Expense.expense_date >= from_date)
    if to_date:
        stmt = stmt.where(Expense.expense_date <= to_date)

    stmt = stmt.order_by(Expense.expense_date.desc(), Expense.created_at.desc())
    all_rows = list(db.scalars(stmt).all())
    total_amount = sum((r.amount_inr for r in all_rows), Decimal("0.00")).quantize(Decimal("0.01"))
    page_rows = all_rows[offset : offset + limit]

    farm_names, crop_names = _lookup_names(user_uuid, db)
    items = [_serialize_expense(r, farm_names, crop_names) for r in page_rows]
    return ExpenseListResponse(items=items, total=len(all_rows), total_amount_inr=total_amount)


def create_expense_for_user(
    current_user: AuthenticatedUser,
    payload: ExpenseCreateRequest,
    db: Session,
) -> ExpenseResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    farm, _crop = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, payload.crop_id)

    resolved_farm_id = payload.farm_id or (farm.id if farm else None)
    expense = Expense(
        user_id=user_uuid,
        farm_id=resolved_farm_id,
        crop_id=payload.crop_id,
        category=payload.category,
        description=payload.description,
        amount_inr=payload.amount_inr,
        expense_date=payload.expense_date,
        payment_mode=payload.payment_mode,
    )
    created = UserOwnedRepository(Expense, db).create(expense)
    farm_names, crop_names = _lookup_names(user_uuid, db)
    return _serialize_expense(created, farm_names, crop_names)


def update_expense_for_user(
    expense_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: ExpenseUpdateRequest,
    db: Session,
) -> ExpenseResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    expense = UserOwnedRepository(Expense, db).get_owned_or_raise(expense_id, user_uuid)
    farm, _crop = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, payload.crop_id)

    expense.farm_id = payload.farm_id or (farm.id if farm else None)
    expense.crop_id = payload.crop_id
    expense.category = payload.category
    expense.description = payload.description
    expense.amount_inr = payload.amount_inr
    expense.expense_date = payload.expense_date
    expense.payment_mode = payload.payment_mode

    db.commit()
    db.refresh(expense)
    farm_names, crop_names = _lookup_names(user_uuid, db)
    return _serialize_expense(expense, farm_names, crop_names)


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
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    offset: int = 0,
    limit: int = 100,
) -> IncomeListResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    _validate_farm_and_crop_ownership(user_uuid, db, farm_id, crop_id)

    stmt = select(Income).where(Income.user_id == user_uuid)
    if farm_id is not None:
        stmt = stmt.where(Income.farm_id == farm_id)
    if crop_id is not None:
        stmt = stmt.where(Income.crop_id == crop_id)
    if source_type:
        stmt = stmt.where(Income.source_type == source_type)
    if from_date:
        stmt = stmt.where(Income.income_date >= from_date)
    if to_date:
        stmt = stmt.where(Income.income_date <= to_date)

    stmt = stmt.order_by(Income.income_date.desc(), Income.created_at.desc())
    all_rows = list(db.scalars(stmt).all())
    total_amount = sum((r.amount_inr for r in all_rows), Decimal("0.00")).quantize(Decimal("0.01"))
    page_rows = all_rows[offset : offset + limit]

    farm_names, crop_names = _lookup_names(user_uuid, db)
    items = [_serialize_income(r, farm_names, crop_names) for r in page_rows]
    return IncomeListResponse(items=items, total=len(all_rows), total_amount_inr=total_amount)


def create_income_for_user(
    current_user: AuthenticatedUser,
    payload: IncomeCreateRequest,
    db: Session,
) -> IncomeResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    farm, _crop = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, payload.crop_id)

    resolved_farm_id = payload.farm_id or (farm.id if farm else None)
    inc = Income(
        user_id=user_uuid,
        farm_id=resolved_farm_id,
        crop_id=payload.crop_id,
        source_type=payload.source_type,
        description=payload.description,
        quantity_quintals=payload.quantity_quintals,
        price_per_quintal_inr=payload.price_per_quintal_inr,
        amount_inr=payload.amount_inr,
        buyer_or_mandi=payload.buyer_or_mandi,
        income_date=payload.income_date,
    )
    created = UserOwnedRepository(Income, db).create(inc)
    farm_names, crop_names = _lookup_names(user_uuid, db)
    return _serialize_income(created, farm_names, crop_names)


def update_income_for_user(
    income_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: IncomeUpdateRequest,
    db: Session,
) -> IncomeResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    inc = UserOwnedRepository(Income, db).get_owned_or_raise(income_id, user_uuid)
    farm, _crop = _validate_farm_and_crop_ownership(user_uuid, db, payload.farm_id, payload.crop_id)

    inc.farm_id = payload.farm_id or (farm.id if farm else None)
    inc.crop_id = payload.crop_id
    inc.source_type = payload.source_type
    inc.description = payload.description
    inc.quantity_quintals = payload.quantity_quintals
    inc.price_per_quintal_inr = payload.price_per_quintal_inr
    inc.amount_inr = payload.amount_inr
    inc.buyer_or_mandi = payload.buyer_or_mandi
    inc.income_date = payload.income_date

    db.commit()
    db.refresh(inc)
    farm_names, crop_names = _lookup_names(user_uuid, db)
    return _serialize_income(inc, farm_names, crop_names)


def delete_income_for_user(
    income_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    UserOwnedRepository(Income, db).delete_for_user(
        income_id, uuid.UUID(current_user.user_id)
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


def get_finance_analytics(
    current_user: AuthenticatedUser,
    db: Session,
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
) -> FinanceAnalyticsResponse:
    """Calculate transparent INR expense, income, profit/loss, and monthly trend metrics."""
    user_uuid = uuid.UUID(current_user.user_id)
    _validate_farm_and_crop_ownership(user_uuid, db, farm_id, crop_id)

    exp_stmt = select(Expense).where(Expense.user_id == user_uuid)
    inc_stmt = select(Income).where(Income.user_id == user_uuid)

    if farm_id is not None:
        exp_stmt = exp_stmt.where(Expense.farm_id == farm_id)
        inc_stmt = inc_stmt.where(Income.farm_id == farm_id)
    if crop_id is not None:
        exp_stmt = exp_stmt.where(Expense.crop_id == crop_id)
        inc_stmt = inc_stmt.where(Income.crop_id == crop_id)
    if from_date:
        exp_stmt = exp_stmt.where(Expense.expense_date >= from_date)
        inc_stmt = inc_stmt.where(Income.income_date >= from_date)
    if to_date:
        exp_stmt = exp_stmt.where(Expense.expense_date <= to_date)
        inc_stmt = inc_stmt.where(Income.income_date <= to_date)

    expenses = list(db.scalars(exp_stmt).all())
    incomes = list(db.scalars(inc_stmt).all())
    farm_names, crop_names = _lookup_names(user_uuid, db)

    total_expenses = sum((e.amount_inr for e in expenses), Decimal("0.00")).quantize(Decimal("0.01"))
    total_income = sum((i.amount_inr for i in incomes), Decimal("0.00")).quantize(Decimal("0.01"))
    net = (total_income - total_expenses).quantize(Decimal("0.01"))

    profit_status = "profit" if net > 0 else ("loss" if net < 0 else "breakeven")

    by_category: Dict[str, Tuple[str, Decimal]] = {}
    by_crop: Dict[str, Tuple[str, Decimal]] = {}
    by_farm: Dict[str, Tuple[str, Decimal]] = {}
    monthly_exp: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    monthly_inc: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

    for e in expenses:
        cat_label = e.category.replace("_", " ").title()
        prev_cat = by_category.get(e.category, (cat_label, Decimal("0.00")))[1]
        by_category[e.category] = (cat_label, prev_cat + e.amount_inr)

        c_key = str(e.crop_id) if e.crop_id else "unassigned"
        c_label = crop_names.get(e.crop_id, "General / Unassigned") if e.crop_id else "General / Unassigned"
        prev_c = by_crop.get(c_key, (c_label, Decimal("0.00")))[1]
        by_crop[c_key] = (c_label, prev_c + e.amount_inr)

        f_key = str(e.farm_id) if e.farm_id else "unassigned"
        f_label = farm_names.get(e.farm_id, "General / Unassigned") if e.farm_id else "General / Unassigned"
        prev_f = by_farm.get(f_key, (f_label, Decimal("0.00")))[1]
        by_farm[f_key] = (f_label, prev_f + e.amount_inr)

        month_key = e.expense_date.strftime("%Y-%m")
        monthly_exp[month_key] += e.amount_inr

    for inc in incomes:
        month_key = inc.income_date.strftime("%Y-%m")
        monthly_inc[month_key] += inc.amount_inr

    all_months = sorted(set(monthly_exp.keys()) | set(monthly_inc.keys()))
    monthly_trends = [
        MonthlyFinancePoint(
            month=m,
            expenses_inr=monthly_exp[m].quantize(Decimal("0.01")),
            income_inr=monthly_inc[m].quantize(Decimal("0.01")),
            net_inr=(monthly_inc[m] - monthly_exp[m]).quantize(Decimal("0.01")),
        )
        for m in all_months
    ]

    return FinanceAnalyticsResponse(
        total_expenses_inr=total_expenses,
        total_income_inr=total_income,
        net_profit_loss_inr=net,
        profit_status=profit_status,
        expenses_by_category=_to_breakdown(by_category, total_expenses),
        crop_wise_expenses=_to_breakdown(by_crop, total_expenses),
        farm_wise_expenses=_to_breakdown(by_farm, total_expenses),
        monthly_trends=monthly_trends,
        transparency_note=TRANSPARENCY_NOTE,
    )

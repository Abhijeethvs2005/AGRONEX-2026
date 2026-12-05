from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.finance import (
    ExpenseCategory,
    ExpenseCreateRequest,
    ExpenseListResponse,
    ExpenseResponse,
    ExpenseUpdateRequest,
    FinanceAnalyticsResponse,
    IncomeCreateRequest,
    IncomeListResponse,
    IncomeResponse,
    IncomeSourceType,
    IncomeUpdateRequest,
)
from app.services.finance_service import (
    create_expense_for_user,
    create_income_for_user,
    delete_expense_for_user,
    delete_income_for_user,
    get_finance_analytics,
    list_expenses_for_user,
    list_income_for_user,
    update_expense_for_user,
    update_income_for_user,
)

router = APIRouter(prefix="/finance", tags=["finance"])


@router.get(
    "/expenses",
    response_model=ExpenseListResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="List Farmer's Expenses",
)
def list_expenses(
    farm_id: Optional[UUID] = Query(default=None),
    crop_id: Optional[UUID] = Query(default=None),
    category: Optional[ExpenseCategory] = Query(default=None),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpenseListResponse:
    """List expenses owned by the authenticated farmer with optional date/farm/crop filters."""
    return list_expenses_for_user(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        category=category,
        from_date=from_date,
        to_date=to_date,
        offset=offset,
        limit=limit,
    )


@router.post(
    "/expenses",
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Add Farm Expense",
)
def create_expense(
    payload: ExpenseCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpenseResponse:
    """Create a categorized farm expense for the authenticated farmer."""
    return create_expense_for_user(current_user=current_user, payload=payload, db=db)


@router.put(
    "/expenses/{expense_id}",
    response_model=ExpenseResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Update Farm Expense",
)
def update_expense(
    expense_id: UUID,
    payload: ExpenseUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpenseResponse:
    """Update a farmer-owned expense."""
    return update_expense_for_user(
        expense_id=expense_id, current_user=current_user, payload=payload, db=db
    )


@router.delete(
    "/expenses/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Delete Farm Expense",
)
def delete_expense(
    expense_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a farmer-owned expense."""
    delete_expense_for_user(expense_id=expense_id, current_user=current_user, db=db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/income",
    response_model=IncomeListResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="List Farmer's Actual Income",
)
def list_income(
    farm_id: Optional[UUID] = Query(default=None),
    crop_id: Optional[UUID] = Query(default=None),
    source_type: Optional[IncomeSourceType] = Query(default=None),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncomeListResponse:
    """List realized income entries owned by the authenticated farmer."""
    return list_income_for_user(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        source_type=source_type,
        from_date=from_date,
        to_date=to_date,
        offset=offset,
        limit=limit,
    )


@router.post(
    "/income",
    response_model=IncomeResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Record Actual Harvest / Crop Sale Income",
)
def create_income(
    payload: IncomeCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncomeResponse:
    """Record actual realized income for the authenticated farmer."""
    return create_income_for_user(current_user=current_user, payload=payload, db=db)


@router.put(
    "/income/{income_id}",
    response_model=IncomeResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Update Income Record",
)
def update_income(
    income_id: UUID,
    payload: IncomeUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncomeResponse:
    """Update a farmer-owned income record."""
    return update_income_for_user(
        income_id=income_id, current_user=current_user, payload=payload, db=db
    )


@router.delete(
    "/income/{income_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Delete Income Record",
)
def delete_income(
    income_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a farmer-owned income record."""
    delete_income_for_user(income_id=income_id, current_user=current_user, db=db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/analytics",
    response_model=FinanceAnalyticsResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Get Transparent INR Financial Analytics",
)
def read_finance_analytics(
    farm_id: Optional[UUID] = Query(default=None),
    crop_id: Optional[UUID] = Query(default=None),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FinanceAnalyticsResponse:
    """Compute actual expenses, actual income, profit/loss, crop/farm breakdowns, and monthly trends."""
    return get_finance_analytics(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        from_date=from_date,
        to_date=to_date,
    )

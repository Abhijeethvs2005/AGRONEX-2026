from datetime import date
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from fastapi.concurrency import run_in_threadpool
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
    FarmingSeason,
    FinanceAnalyticsResponse,
    IncomeCreateRequest,
    IncomeListResponse,
    IncomePaymentStatus,
    IncomeResponse,
    IncomeSourceType,
    IncomeUpdateRequest,
    LoanCreateRequest,
    LoanListResponse,
    LoanRepaymentCreateRequest,
    LoanRepaymentResponse,
    LoanResponse,
    LoanUpdateRequest,
)
from app.services.finance_service import (
    attach_expense_receipt_for_user,
    create_expense_for_user,
    create_income_for_user,
    create_loan_for_user,
    delete_expense_for_user,
    delete_income_for_user,
    delete_loan_for_user,
    get_expense_receipt_for_user,
    get_finance_analytics,
    list_expenses_for_user,
    list_income_for_user,
    list_loan_repayments_for_user,
    list_loans_for_user,
    record_loan_repayment_for_user,
    update_expense_for_user,
    update_income_for_user,
    update_loan_for_user,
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
    season: Optional[FarmingSeason] = Query(default=None),
    search: Optional[str] = Query(default=None),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpenseListResponse:
    """List expenses owned by the authenticated farmer with filters and summaries."""
    return list_expenses_for_user(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        category=category,
        season=season,
        search=search,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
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


@router.post(
    "/expenses/{expense_id}/receipt",
    response_model=ExpenseResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Attach Receipt Image or PDF to Expense",
)
async def upload_expense_receipt(
    expense_id: UUID,
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpenseResponse:
    raw_bytes = await file.read(2 * 1024 * 1024 + 1)
    return await run_in_threadpool(
        attach_expense_receipt_for_user,
        expense_id=expense_id,
        current_user=current_user,
        filename=file.filename or "receipt",
        raw_bytes=raw_bytes,
        db=db,
    )


@router.get(
    "/expenses/{expense_id}/receipt",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Download Farmer Expense Receipt",
)
def download_expense_receipt(
    expense_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    filename, mime_type, raw_bytes = get_expense_receipt_for_user(
        expense_id=expense_id, current_user=current_user, db=db
    )
    return Response(
        content=raw_bytes,
        media_type=mime_type,
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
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
    summary="List Farmer's Income",
)
def list_income(
    farm_id: Optional[UUID] = Query(default=None),
    crop_id: Optional[UUID] = Query(default=None),
    source_type: Optional[IncomeSourceType] = Query(default=None),
    payment_status: Optional[IncomePaymentStatus] = Query(default=None),
    season: Optional[FarmingSeason] = Query(default=None),
    search: Optional[str] = Query(default=None),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncomeListResponse:
    """List income entries owned by the authenticated farmer with cash vs pending metrics."""
    return list_income_for_user(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        source_type=source_type,
        payment_status=payment_status,
        season=season,
        search=search,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
        offset=offset,
        limit=limit,
    )


@router.post(
    "/income",
    response_model=IncomeResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Record Harvest / Crop Sale Income",
)
def create_income(
    payload: IncomeCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncomeResponse:
    """Record realized or pending crop sale / farm income for the authenticated farmer."""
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
    season: Optional[FarmingSeason] = Query(default=None),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FinanceAnalyticsResponse:
    """Compute actual expenses, income, cash received, receivables, crop P&L, and loan separation."""
    return get_finance_analytics(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
    )


@router.get(
    "/loans",
    response_model=LoanListResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="List Farmer Agricultural Loans",
)
def list_loans(
    farm_id: Optional[UUID] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LoanListResponse:
    """List farm loans and outstanding principal summary separately from farm income."""
    return list_loans_for_user(current_user=current_user, db=db, farm_id=farm_id)


@router.post(
    "/loans",
    response_model=LoanResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Record Agricultural Loan",
)
def create_loan(
    payload: LoanCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LoanResponse:
    return create_loan_for_user(current_user=current_user, payload=payload, db=db)


@router.put(
    "/loans/{loan_id}",
    response_model=LoanResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Update Agricultural Loan",
)
def update_loan(
    loan_id: UUID,
    payload: LoanUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LoanResponse:
    return update_loan_for_user(loan_id=loan_id, current_user=current_user, payload=payload, db=db)


@router.delete(
    "/loans/{loan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Delete Agricultural Loan",
)
def delete_loan(
    loan_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    delete_loan_for_user(loan_id=loan_id, current_user=current_user, db=db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/loans/{loan_id}/repayments",
    response_model=List[LoanRepaymentResponse],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="List Repayments for a Loan",
)
def list_loan_repayments(
    loan_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[LoanRepaymentResponse]:
    return list_loan_repayments_for_user(loan_id=loan_id, current_user=current_user, db=db)


@router.post(
    "/loans/{loan_id}/repayments",
    response_model=LoanRepaymentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Record Loan Repayment",
)
def create_loan_repayment(
    loan_id: UUID,
    payload: LoanRepaymentCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LoanRepaymentResponse:
    return record_loan_repayment_for_user(loan_id=loan_id, current_user=current_user, payload=payload, db=db)

from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.finance import FarmingSeason
from app.schemas.reports import FarmReportResponse, ReportType
from app.services.report_service import (
    export_report_csv,
    export_report_pdf,
    generate_farm_report,
)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get(
    "/generate",
    response_model=FarmReportResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Generate Financial & Agricultural Report",
)
def read_farm_report(
    report_type: ReportType = Query(default="overall_financial"),
    farm_id: Optional[UUID] = Query(default=None),
    crop_id: Optional[UUID] = Query(default=None),
    season: Optional[FarmingSeason] = Query(default=None),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmReportResponse:
    """Generate a database-backed farm report consistent with Farm Finance."""
    return generate_farm_report(
        current_user=current_user,
        db=db,
        report_type=report_type,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
    )


@router.get(
    "/export/csv",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Export Farm Report as CSV",
)
def download_farm_report_csv(
    report_type: ReportType = Query(default="overall_financial"),
    farm_id: Optional[UUID] = Query(default=None),
    crop_id: Optional[UUID] = Query(default=None),
    season: Optional[FarmingSeason] = Query(default=None),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    report = generate_farm_report(
        current_user=current_user,
        db=db,
        report_type=report_type,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
    )
    csv_bytes = export_report_csv(report)
    filename = f"agronex_{report_type}_report.csv"
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/export/pdf",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Export Farm Report as PDF",
)
def download_farm_report_pdf(
    report_type: ReportType = Query(default="overall_financial"),
    farm_id: Optional[UUID] = Query(default=None),
    crop_id: Optional[UUID] = Query(default=None),
    season: Optional[FarmingSeason] = Query(default=None),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    report = generate_farm_report(
        current_user=current_user,
        db=db,
        report_type=report_type,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
    )
    pdf_bytes = export_report_pdf(report, db=db, user_id=current_user.user_id)
    filename = f"agronex_{report_type}_report.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limit
from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.scheme import (
    GovernmentSchemeDetail,
    MyEligibilityResponse,
    RskGuidanceResponse,
    SchemeCategoriesResponse,
    SchemeEligibilityCheckRequest,
    SchemeEligibilityCheckResponse,
    SchemeListResponse,
)
from app.services.scheme_service import (
    check_scheme_eligibility_for_user,
    get_my_eligibility_checks,
    get_rsk_guidance,
    get_scheme_categories,
    get_scheme_detail_for_user,
    list_schemes_for_user,
)

router = APIRouter(prefix="/schemes", tags=["schemes"])


@router.get(
    "",
    response_model=SchemeListResponse,
    responses={401: {"model": ErrorResponse}},
    summary="List Government Agricultural Schemes",
)
def list_schemes(
    q: Optional[str] = Query(default=None, max_length=120),
    scheme_type: Optional[str] = Query(default=None),
    crop_category: Optional[str] = Query(default=None),
    farming_category: Optional[str] = Query(default=None),
    landholding_category: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    profile_match_only: bool = Query(default=False),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SchemeListResponse:
    """List Central & Karnataka agricultural schemes with search, filters, and profile matching."""
    return list_schemes_for_user(
        current_user=current_user,
        db=db,
        q=q,
        scheme_type=scheme_type,
        crop_category=crop_category,
        farming_category=farming_category,
        landholding_category=landholding_category,
        status_filter=status,
        profile_match_only=profile_match_only,
    )


@router.get(
    "/categories",
    response_model=SchemeCategoriesResponse,
    responses={401: {"model": ErrorResponse}},
    summary="Get Scheme Filter Categories",
)
def scheme_categories(
    _current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SchemeCategoriesResponse:
    """Return available scheme types, categories, crop facets, and status values."""
    return get_scheme_categories(db=db)


@router.get(
    "/my-eligibility",
    response_model=MyEligibilityResponse,
    responses={401: {"model": ErrorResponse}},
    summary="Get Farmer Saved Eligibility Checks & Profile Prefill",
)
def my_eligibility(
    limit: int = Query(default=30, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MyEligibilityResponse:
    """Return authenticated farmer's saved eligibility assessments and AGRONEX profile prefill."""
    return get_my_eligibility_checks(current_user=current_user, db=db, limit=limit)


@router.get(
    "/rsk",
    response_model=RskGuidanceResponse,
    responses={401: {"model": ErrorResponse}},
    summary="Get Karnataka Raitha Samparka Kendra (RSK) Guidance",
)
def rsk_guidance(
    district: Optional[str] = Query(default=None, max_length=120),
    taluk: Optional[str] = Query(default=None, max_length=120),
    _current_user: AuthenticatedUser = Depends(get_current_user),
) -> RskGuidanceResponse:
    """Return verified Karnataka RSK directory portals, helpline, and district/taluk selector data."""
    return get_rsk_guidance(district=district, taluk=taluk)


@router.post(
    "/check-eligibility",
    response_model=SchemeEligibilityCheckResponse,
    dependencies=[Depends(rate_limit("schemes_eligibility", max_requests=20, window_seconds=60))],
    responses={
        401: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
    summary="Check Preliminary Scheme Eligibility",
)
def check_eligibility(
    payload: SchemeEligibilityCheckRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SchemeEligibilityCheckResponse:
    """Evaluate documented scheme rules against AGRONEX profile + farmer inputs and persist results."""
    return check_scheme_eligibility_for_user(
        current_user=current_user,
        payload=payload,
        db=db,
        settings=settings,
    )


@router.get(
    "/{scheme_id}",
    response_model=GovernmentSchemeDetail,
    responses={
        401: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
    summary="Get Scheme Details",
)
def get_scheme_detail(
    scheme_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GovernmentSchemeDetail:
    """Fetch complete details, documents, application steps, and FAQs for a scheme."""
    return get_scheme_detail_for_user(scheme_id=scheme_id, current_user=current_user, db=db)

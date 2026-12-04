from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.farm import FarmResponse
from app.schemas.profile import (
    FarmerOnboardingRequest,
    FarmerOnboardingResponse,
    UserProfileResponse,
    UserProfileUpdateRequest,
)
from app.services.profile_service import (
    complete_farmer_onboarding,
    require_profile_for_user,
    upsert_user_profile,
)

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get(
    "",
    response_model=UserProfileResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Authentication required"},
        404: {"model": ErrorResponse, "description": "Profile not found"},
    },
    summary="Get Current Farmer Profile",
)
def get_my_profile(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Return the authenticated farmer's profile."""
    profile = require_profile_for_user(current_user=current_user, db=db)
    return UserProfileResponse.model_validate(profile)


@router.put(
    "",
    response_model=UserProfileResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Authentication required"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
    summary="Create or Update Current Farmer Profile",
)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Create or update the profile bound to the authenticated user ID."""
    profile = upsert_user_profile(current_user=current_user, payload=payload, db=db)
    return UserProfileResponse.model_validate(profile)


@router.post(
    "/onboarding",
    response_model=FarmerOnboardingResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse, "description": "Authentication required"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
    summary="Complete Farmer Onboarding & Create Initial Farm",
)
def onboard_farmer(
    payload: FarmerOnboardingRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmerOnboardingResponse:
    """Save farmer profile details, mark onboarding complete, and register the initial farm."""
    result = complete_farmer_onboarding(current_user=current_user, payload=payload, db=db)
    return FarmerOnboardingResponse(
        profile=UserProfileResponse.model_validate(result.profile),
        farm=FarmResponse.model_validate(result.farm),
    )

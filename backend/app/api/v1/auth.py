from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError
from app.core.security import AuthenticatedUser, bearer_scheme, get_current_user
from app.database.session import get_db
from app.schemas.auth import (
    AuthLoginRequest,
    AuthRegisterRequest,
    AuthRegisterResponse,
    AuthSessionResponse,
    LogoutResponse,
    ResendConfirmationRequest,
    ResendConfirmationResponse,
)
from app.schemas.common import AuthMeResponse, ErrorResponse
from app.schemas.profile import UserProfileResponse
from app.services.auth_service import (
    login_farmer,
    logout_farmer,
    register_farmer,
    resend_confirmation_email,
)
from app.services.profile_service import get_profile_for_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=AuthRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Registration rejected by Supabase Auth"},
        409: {"model": ErrorResponse, "description": "Email or phone already registered"},
        422: {"model": ErrorResponse, "description": "Validation error or weak password"},
        429: {"model": ErrorResponse, "description": "Email rate limit or cooldown active"},
        503: {"model": ErrorResponse, "description": "Supabase Auth or DB not configured"},
    },
    summary="Register Farmer via Supabase Auth",
)
def register(
    payload: AuthRegisterRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthRegisterResponse:
    """Create a user in Supabase Auth and initialize their farmer profile."""
    return register_farmer(payload=payload, db=db, settings=settings)


@router.post(
    "/resend-confirmation",
    response_model=ResendConfirmationResponse,
    responses={
        422: {"model": ErrorResponse, "description": "Invalid email format"},
        429: {"model": ErrorResponse, "description": "60s cooldown or email rate limit exceeded"},
        503: {"model": ErrorResponse, "description": "Supabase Auth not configured"},
    },
    summary="Resend Email Confirmation Link (60s Cooldown)",
)
def resend_confirmation(
    payload: ResendConfirmationRequest,
    settings: Settings = Depends(get_settings),
) -> ResendConfirmationResponse:
    """Resend confirmation email through Supabase Auth with a 60-second cooldown."""
    return resend_confirmation_email(payload=payload, settings=settings)


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        422: {"model": ErrorResponse, "description": "Validation error"},
        503: {"model": ErrorResponse, "description": "Supabase Auth or DB not configured"},
    },
    summary="Login via Supabase Auth",
)
def login(
    payload: AuthLoginRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthSessionResponse:
    """Authenticate credentials against Supabase Auth and return the active session."""
    return login_farmer(payload=payload, db=db, settings=settings)


@router.post(
    "/logout",
    response_model=LogoutResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid Bearer token"},
        503: {"model": ErrorResponse, "description": "Supabase Auth not configured"},
    },
    summary="Logout Current Session",
)
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    _current_user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> LogoutResponse:
    """Revoke the active Supabase Auth session for the caller's Bearer token."""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Missing Bearer token")
    return logout_farmer(access_token=credentials.credentials, settings=settings)


@router.get(
    "/me",
    response_model=AuthMeResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid Supabase JWT"},
        503: {"model": ErrorResponse, "description": "Supabase Auth or DB not configured"},
    },
    summary="Get Authenticated Identity & Profile Summary",
)
def read_authenticated_identity(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    """Validate the Supabase JWT and return verified identity + farmer profile."""
    profile = get_profile_for_user(current_user=current_user, db=db)
    serialized_profile = UserProfileResponse.model_validate(profile) if profile else None
    return AuthMeResponse(
        user_id=current_user.user_id,
        email=current_user.email or (profile.email if profile else None),
        phone=current_user.phone or (profile.phone if profile else None),
        role=current_user.role,
        aal=current_user.aal,
        onboarding_completed=bool(profile.onboarding_completed) if profile else False,
        profile=serialized_profile,
    )

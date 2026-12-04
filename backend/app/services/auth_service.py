import uuid
from typing import Optional

import httpx
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import (
    AppError,
    AuthenticationError,
    ServiceUnavailableError,
)
from app.core.logging import get_logger
from app.database.supabase_client import get_supabase_anon_client
from app.models.user_profile import UserProfile
from app.schemas.auth import (
    AuthLoginRequest,
    AuthRegisterRequest,
    AuthRegisterResponse,
    AuthSessionResponse,
    AuthUserSummary,
    LogoutResponse,
)

logger = get_logger(__name__)


def _upsert_initial_profile(
    db: Session,
    user_id: uuid.UUID,
    email: Optional[str],
    full_name: str,
    phone: Optional[str] = None,
    preferred_language: str = "en",
    state: str = "Karnataka",
    district: Optional[str] = None,
    village: Optional[str] = None,
) -> UserProfile:
    profile = db.get(UserProfile, user_id)
    try:
        if profile is None:
            profile = UserProfile(
                id=user_id,
                full_name=full_name,
                email=email,
                phone=phone,
                preferred_language=preferred_language,
                state=state,
                district=district,
                village=village,
                onboarding_completed=False,
            )
            db.add(profile)
            db.commit()
            db.refresh(profile)
        elif email and not profile.email:
            profile.email = email
            db.commit()
            db.refresh(profile)
    except IntegrityError as exc:
        db.rollback()
        raise AppError(
            message="An account with this email or phone number already exists.",
            status_code=409,
            code="account_conflict",
        ) from exc
    return profile


def register_farmer(
    payload: AuthRegisterRequest,
    db: Session,
    settings: Settings,
) -> AuthRegisterResponse:
    """Register a user via Supabase Auth and initialize their farmer profile."""
    supabase = get_supabase_anon_client(settings)

    try:
        auth_res = supabase.auth.sign_up(
            {
                "email": payload.email,
                "password": payload.password,
                "options": {
                    "data": {
                        "full_name": payload.full_name,
                        "preferred_language": payload.preferred_language,
                    }
                },
            }
        )
    except Exception as exc:
        logger.warning("Supabase sign_up failed: %s", exc.__class__.__name__)
        raise AppError(
            message=str(exc) or "Registration failed with Supabase Auth",
            status_code=400,
            code="registration_failed",
        ) from exc

    user = getattr(auth_res, "user", None)
    if user is None or not getattr(user, "id", None):
        raise AppError(
            message="Supabase Auth did not return a registered user",
            status_code=400,
            code="registration_failed",
        )

    identities = getattr(user, "identities", None)
    if isinstance(identities, list) and len(identities) == 0:
        raise AppError(
            message="An account with this email is already registered. Please sign in instead.",
            status_code=409,
            code="email_already_registered",
        )

    user_uuid = uuid.UUID(str(user.id))
    profile = _upsert_initial_profile(
        db=db,
        user_id=user_uuid,
        email=getattr(user, "email", None) or payload.email,
        full_name=payload.full_name,
        phone=payload.phone,
        preferred_language=payload.preferred_language,
        state=payload.state,
        district=payload.district,
        village=payload.village,
    )

    session = getattr(auth_res, "session", None)
    session_payload: Optional[AuthSessionResponse] = None
    if session is not None and getattr(session, "access_token", None):
        session_payload = AuthSessionResponse(
            access_token=session.access_token,
            refresh_token=getattr(session, "refresh_token", None),
            token_type=getattr(session, "token_type", "bearer") or "bearer",
            expires_in=getattr(session, "expires_in", None),
            user=AuthUserSummary(
                user_id=str(user_uuid),
                email=profile.email,
                role=getattr(user, "role", "authenticated") or "authenticated",
                onboarding_completed=profile.onboarding_completed,
            ),
        )

    return AuthRegisterResponse(
        user_id=str(user_uuid),
        email=profile.email,
        profile_initialized=True,
        email_confirmation_required=session_payload is None,
        session=session_payload,
    )


def login_farmer(
    payload: AuthLoginRequest,
    db: Session,
    settings: Settings,
) -> AuthSessionResponse:
    """Authenticate a farmer via Supabase Auth and return the live Supabase session."""
    supabase = get_supabase_anon_client(settings)

    try:
        auth_res = supabase.auth.sign_in_with_password(
            {"email": payload.email, "password": payload.password}
        )
    except Exception as exc:
        logger.info("Supabase login rejected: %s", exc.__class__.__name__)
        raise AuthenticationError(
            message="Invalid email or password",
        ) from exc

    user = getattr(auth_res, "user", None)
    session = getattr(auth_res, "session", None)
    if user is None or session is None or not getattr(session, "access_token", None):
        raise AuthenticationError("Supabase Auth did not return an active session")

    user_uuid = uuid.UUID(str(user.id))
    user_meta = getattr(user, "user_metadata", None) or {}
    fallback_name = user_meta.get("full_name") or (payload.email.split("@")[0])
    profile = _upsert_initial_profile(
        db=db,
        user_id=user_uuid,
        email=getattr(user, "email", None) or payload.email,
        full_name=fallback_name,
        preferred_language=user_meta.get("preferred_language", "en"),
    )

    return AuthSessionResponse(
        access_token=session.access_token,
        refresh_token=getattr(session, "refresh_token", None),
        token_type=getattr(session, "token_type", "bearer") or "bearer",
        expires_in=getattr(session, "expires_in", None),
        user=AuthUserSummary(
            user_id=str(user_uuid),
            email=profile.email,
            role=getattr(user, "role", "authenticated") or "authenticated",
            onboarding_completed=profile.onboarding_completed,
        ),
    )


def logout_farmer(access_token: str, settings: Settings) -> LogoutResponse:
    """Revoke the active Supabase session using GoTrue's /auth/v1/logout endpoint."""
    if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:
        raise ServiceUnavailableError(
            message="Supabase Auth is not configured (missing SUPABASE_URL or SUPABASE_ANON_KEY)",
            code="auth_not_configured",
        )

    logout_url = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/logout"
    try:
        response = httpx.post(
            logout_url,
            headers={
                "apikey": settings.SUPABASE_ANON_KEY,
                "Authorization": f"Bearer {access_token}",
            },
            timeout=5.0,
        )
    except httpx.HTTPError as exc:
        logger.warning("Supabase logout request failed: %s", exc.__class__.__name__)
        raise ServiceUnavailableError(
            message="Unable to reach Supabase Auth to complete logout",
            code="auth_service_unavailable",
        ) from exc

    if response.status_code not in (200, 204):
        raise AuthenticationError("Session could not be revoked by Supabase Auth")

    return LogoutResponse(logged_out=True)

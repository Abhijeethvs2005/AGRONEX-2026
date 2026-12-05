import math
import threading
import time
import uuid
from typing import Dict, Optional

import httpx
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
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
    ResendConfirmationRequest,
    ResendConfirmationResponse,
)

logger = get_logger(__name__)

EMAIL_COOLDOWN_SECONDS = 60
_email_cooldown_lock = threading.Lock()
_email_cooldown_until: Dict[str, float] = {}


def clear_signup_cooldowns() -> None:
    """Clear in-memory email confirmation cooldowns (used by automated tests)."""
    with _email_cooldown_lock:
        _email_cooldown_until.clear()


def _remaining_email_cooldown(email: str) -> int:
    key = email.strip().lower()
    now = time.monotonic()
    with _email_cooldown_lock:
        expires_at = _email_cooldown_until.get(key)
        if expires_at is None:
            return 0
        if now >= expires_at:
            _email_cooldown_until.pop(key, None)
            return 0
        return max(1, math.ceil(expires_at - now))


def _record_email_cooldown(email: str, seconds: int = EMAIL_COOLDOWN_SECONDS) -> None:
    key = email.strip().lower()
    with _email_cooldown_lock:
        _email_cooldown_until[key] = time.monotonic() + seconds


def _map_supabase_signup_error(exc: Exception) -> AppError:
    """Translate raw Supabase Auth exceptions into safe, user-friendly HTTP responses."""
    raw_msg = str(exc or "").strip()
    lower = raw_msg.lower()
    err_code = str(getattr(exc, "code", "") or "").lower()
    status_val = getattr(exc, "status", None)

    if isinstance(exc, httpx.HTTPError) or "connect" in lower or "timeout" in lower:
        return ServiceUnavailableError(
            message="Unable to reach the authentication service right now. Please check your connection and try again.",
            code="auth_service_unavailable",
        )

    if (
        err_code in {"over_email_send_rate_limit", "over_request_rate_limit"}
        or status_val == 429
        or "rate limit" in lower
        or "too many requests" in lower
    ):
        return AppError(
            message=(
                "Too many verification emails were requested recently. "
                "Please wait a few minutes before trying again, or sign in if your account already exists."
            ),
            status_code=429,
            code="email_rate_limit_exceeded",
            headers={"Retry-After": "60"},
        )

    if (
        err_code in {"user_already_exists", "email_exists"}
        or "already registered" in lower
        or "already exists" in lower
    ):
        return AppError(
            message="An account with this email is already registered. Please sign in instead.",
            status_code=409,
            code="email_already_registered",
        )

    if (
        err_code == "email_address_invalid"
        or "invalid email" in lower
        or "unable to validate email" in lower
    ):
        return AppError(
            message="Please enter a valid email address.",
            status_code=422,
            code="invalid_email",
        )

    if (
        err_code == "weak_password"
        or ("password" in lower and any(w in lower for w in ("weak", "short", "least", "character", "strength")))
    ):
        return AppError(
            message="Password is too weak. Use at least 8 characters with letters and numbers.",
            status_code=422,
            code="weak_password",
        )

    return AppError(
        message="Unable to complete registration right now. Please review your details and try again.",
        status_code=400,
        code="registration_failed",
    )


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
    except SQLAlchemyError:
        db.rollback()
        raise
    return profile


def register_farmer(
    payload: AuthRegisterRequest,
    db: Session,
    settings: Settings,
) -> AuthRegisterResponse:
    """Register a user via Supabase Auth and initialize their farmer profile without duplicate sign-ups."""
    # Prevent duplicate Supabase Auth sign_up calls when an account already exists locally
    existing_email_id = db.scalar(
        select(UserProfile.id).where(func.lower(UserProfile.email) == payload.email.lower())
    )
    if existing_email_id is not None:
        raise AppError(
            message="An account with this email is already registered. Please sign in instead.",
            status_code=409,
            code="email_already_registered",
        )

    if payload.phone:
        existing_phone_id = db.scalar(
            select(UserProfile.id).where(UserProfile.phone == payload.phone)
        )
        if existing_phone_id is not None:
            raise AppError(
                message="An account with this phone number is already registered. Please sign in instead.",
                status_code=409,
                code="phone_already_registered",
            )

    remaining = _remaining_email_cooldown(payload.email)
    if remaining > 0:
        raise AppError(
            message=(
                f"A registration confirmation was recently sent for this email. "
                f"Please check your inbox or wait {remaining}s before trying again."
            ),
            status_code=429,
            code="confirmation_cooldown",
            headers={"Retry-After": str(remaining)},
        )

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
        raise _map_supabase_signup_error(exc) from exc

    user = getattr(auth_res, "user", None)
    if user is None or not getattr(user, "id", None):
        raise AppError(
            message="Registration could not be completed by the authentication provider.",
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

    email_confirmation_required = session_payload is None
    if email_confirmation_required:
        _record_email_cooldown(payload.email)
        status_msg = (
            "Account created. Please verify your email using the link sent to your inbox, then sign in."
        )
    else:
        status_msg = "Account created successfully."

    return AuthRegisterResponse(
        user_id=str(user_uuid),
        email=profile.email,
        profile_initialized=True,
        email_confirmation_required=email_confirmation_required,
        message=status_msg,
        session=session_payload,
    )


def resend_confirmation_email(
    payload: ResendConfirmationRequest,
    settings: Settings,
) -> ResendConfirmationResponse:
    """Resend a Supabase Auth signup confirmation email with a strict 60-second cooldown."""
    remaining = _remaining_email_cooldown(payload.email)
    if remaining > 0:
        raise AppError(
            message=f"Please wait {remaining}s before requesting another confirmation email.",
            status_code=429,
            code="confirmation_cooldown",
            headers={"Retry-After": str(remaining)},
        )

    supabase = get_supabase_anon_client(settings)
    try:
        supabase.auth.resend({"type": "signup", "email": payload.email})
    except Exception as exc:
        logger.warning("Supabase resend confirmation failed: %s", exc.__class__.__name__)
        raise _map_supabase_signup_error(exc) from exc

    _record_email_cooldown(payload.email)
    return ResendConfirmationResponse(
        sent=True,
        cooldown_seconds=EMAIL_COOLDOWN_SECONDS,
        message="If an unconfirmed account exists for this email, a fresh verification link has been sent.",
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

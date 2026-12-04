from typing import Optional

from supabase import Client, create_client

from app.core.config import Settings, get_settings
from app.core.exceptions import ServiceUnavailableError


def get_supabase_anon_client(settings: Optional[Settings] = None) -> Client:
    """Create a Supabase client using public anon credentials for Auth operations."""
    active_settings = settings or get_settings()
    if not active_settings.SUPABASE_URL or not active_settings.SUPABASE_ANON_KEY:
        raise ServiceUnavailableError(
            message="Supabase Auth is not configured (missing SUPABASE_URL or SUPABASE_ANON_KEY)",
            code="auth_not_configured",
        )
    try:
        return create_client(active_settings.SUPABASE_URL, active_settings.SUPABASE_ANON_KEY)
    except Exception as exc:
        raise ServiceUnavailableError(
            message="Invalid SUPABASE_URL or SUPABASE_ANON_KEY configuration in backend/.env.",
            code="auth_invalid_config",
        ) from exc


def get_supabase_admin_client(settings: Optional[Settings] = None) -> Client:
    """Create a backend-only Supabase client using service-role credentials.

    Never expose this client or its credentials to frontend responses or logs.
    """
    active_settings = settings or get_settings()
    if not active_settings.SUPABASE_URL or not active_settings.SUPABASE_SERVICE_ROLE_KEY:
        raise ServiceUnavailableError(
            message="Supabase admin client requires SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY",
            code="supabase_not_configured",
        )
    try:
        return create_client(active_settings.SUPABASE_URL, active_settings.SUPABASE_SERVICE_ROLE_KEY)
    except Exception as exc:
        raise ServiceUnavailableError(
            message="Invalid SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY configuration in backend/.env.",
            code="supabase_invalid_config",
        ) from exc

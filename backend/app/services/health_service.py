from app.core.config import Settings
from app.database.session import check_database_connection
from app.schemas.common import ApiInfoResponse
from app.schemas.health import DatabaseHealthStatus, HealthResponse


def get_health_status(settings: Settings) -> HealthResponse:
    """Build truthful service & database health metadata."""
    db_probe = check_database_connection(settings)
    auth_configured = bool(settings.SUPABASE_URL or settings.SUPABASE_JWT_SECRET)
    overall_status = "ok" if db_probe["connected"] else "degraded"

    return HealthResponse(
        status=overall_status,
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        database=DatabaseHealthStatus(**db_probe),
        auth_configured=auth_configured,
    )


def get_api_info(settings: Settings) -> ApiInfoResponse:
    """Build API v1 metadata response."""
    return ApiInfoResponse(
        name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        api_prefix=settings.API_V1_PREFIX,
        docs_url="/docs",
        auth_provider="Supabase Auth (JWT / JWKS)",
        auth_configured=bool(settings.SUPABASE_URL or settings.SUPABASE_JWT_SECRET),
        database_configured=bool(settings.DATABASE_URL),
        endpoints=[
            "/health",
            f"{settings.API_V1_PREFIX}",
            f"{settings.API_V1_PREFIX}/health",
            f"{settings.API_V1_PREFIX}/auth/register",
            f"{settings.API_V1_PREFIX}/auth/login",
            f"{settings.API_V1_PREFIX}/auth/logout",
            f"{settings.API_V1_PREFIX}/auth/me",
            f"{settings.API_V1_PREFIX}/profile",
            f"{settings.API_V1_PREFIX}/profile/onboarding",
            f"{settings.API_V1_PREFIX}/farms",
            f"{settings.API_V1_PREFIX}/crops",
            f"{settings.API_V1_PREFIX}/crops/catalog",
            f"{settings.API_V1_PREFIX}/crops/activities",
            f"{settings.API_V1_PREFIX}/assistant/chat",
            f"{settings.API_V1_PREFIX}/assistant/conversations",
            f"{settings.API_V1_PREFIX}/weather/current",
            f"{settings.API_V1_PREFIX}/weather/forecast",
            f"{settings.API_V1_PREFIX}/market/prices",
            f"{settings.API_V1_PREFIX}/market/history",
            f"{settings.API_V1_PREFIX}/market/compare",
            f"{settings.API_V1_PREFIX}/soil",
            f"{settings.API_V1_PREFIX}/soil/reference",
            f"{settings.API_V1_PREFIX}/crop-doctor/model-info",
            f"{settings.API_V1_PREFIX}/crop-doctor/analyze",
            f"{settings.API_V1_PREFIX}/crop-doctor/records",
            f"{settings.API_V1_PREFIX}/finance/expenses",
            f"{settings.API_V1_PREFIX}/finance/income",
            f"{settings.API_V1_PREFIX}/finance/analytics",
            f"{settings.API_V1_PREFIX}/notifications",
        ],
    )

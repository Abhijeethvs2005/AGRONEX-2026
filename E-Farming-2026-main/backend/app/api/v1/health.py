from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.health import HealthResponse
from app.services.health_service import get_health_status

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description="Returns service availability and live database connectivity status without fabricating DB connections.",
)
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return API availability and real database probe status."""
    return get_health_status(settings)

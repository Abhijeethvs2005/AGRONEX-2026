from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.common import ApiInfoResponse
from app.services.health_service import get_api_info

router = APIRouter()


@router.get(
    "",
    response_model=ApiInfoResponse,
    summary="API v1 Information",
    description="Returns metadata and available foundation endpoints for AGRONEX API v1.",
)
def api_info(settings: Settings = Depends(get_settings)) -> ApiInfoResponse:
    """Return AGRONEX API v1 service metadata."""
    return get_api_info(settings)

"""Pydantic request and response schemas."""

from app.schemas.auth import (
    AuthLoginRequest,
    AuthRegisterRequest,
    AuthRegisterResponse,
    AuthSessionResponse,
    AuthUserSummary,
    LogoutResponse,
)
from app.schemas.common import ApiInfoResponse, AuthMeResponse, ErrorDetail, ErrorResponse
from app.schemas.crop import (
    CropActivityCreateRequest,
    CropActivityListResponse,
    CropActivityResponse,
    CropActivityUpdateRequest,
    CropCatalogEntry,
    CropCatalogResponse,
    CropCreateRequest,
    CropListResponse,
    CropResponse,
    CropSupportAdvisory,
    CropUpdateRequest,
)
from app.schemas.farm import FarmCreateRequest, FarmListResponse, FarmResponse, FarmUpdateRequest
from app.schemas.health import DatabaseHealthStatus, HealthResponse
from app.schemas.profile import (
    FarmerOnboardingRequest,
    FarmerOnboardingResponse,
    UserProfileResponse,
    UserProfileUpdateRequest,
)

__all__ = [
    "ApiInfoResponse",
    "AuthLoginRequest",
    "AuthMeResponse",
    "AuthRegisterRequest",
    "AuthRegisterResponse",
    "AuthSessionResponse",
    "AuthUserSummary",
    "CropActivityCreateRequest",
    "CropActivityListResponse",
    "CropActivityResponse",
    "CropActivityUpdateRequest",
    "CropCatalogEntry",
    "CropCatalogResponse",
    "CropCreateRequest",
    "CropListResponse",
    "CropResponse",
    "CropSupportAdvisory",
    "CropUpdateRequest",
    "DatabaseHealthStatus",
    "ErrorDetail",
    "ErrorResponse",
    "FarmCreateRequest",
    "FarmListResponse",
    "FarmResponse",
    "FarmUpdateRequest",
    "FarmerOnboardingRequest",
    "FarmerOnboardingResponse",
    "HealthResponse",
    "LogoutResponse",
    "UserProfileResponse",
    "UserProfileUpdateRequest",
]

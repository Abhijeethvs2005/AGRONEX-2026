from typing import Any, List, Optional

from pydantic import BaseModel

from app.schemas.profile import UserProfileResponse


class ErrorDetail(BaseModel):
    """Standardized error envelope body."""

    code: str
    message: str
    details: Optional[Any] = None
    request_id: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standardized error response schema."""

    error: ErrorDetail


class ApiInfoResponse(BaseModel):
    """Metadata returned by the API v1 root information endpoint."""

    name: str
    version: str
    environment: str
    api_prefix: str
    docs_url: str
    auth_provider: str
    auth_configured: bool
    database_configured: bool
    endpoints: List[str]


class AuthMeResponse(BaseModel):
    """Verified identity and profile summary for GET /api/v1/auth/me."""

    user_id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    role: str
    aal: Optional[str] = None
    onboarding_completed: bool = False
    profile: Optional[UserProfileResponse] = None

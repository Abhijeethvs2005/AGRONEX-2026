from typing import Optional

from pydantic import BaseModel


class DatabaseHealthStatus(BaseModel):
    """Truthful database probe status without exposing credentials."""

    configured: bool
    connected: bool
    status: str
    dialect: Optional[str] = None
    detail: str


class HealthResponse(BaseModel):
    """Schema returned by health check endpoints."""

    status: str
    service: str
    version: str
    environment: str
    database: DatabaseHealthStatus
    auth_configured: bool

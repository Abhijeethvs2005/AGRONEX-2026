from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

ConsultationMethod = Literal["online", "phone", "field_visit", "hybrid"]
AvailabilityStatus = Literal["available", "busy", "unavailable"]
ApprovalStatus = Literal["pending", "approved", "rejected", "suspended"]
ConsultationStatus = Literal[
    "submitted",
    "pending_assignment",
    "assigned",
    "in_progress",
    "answered",
    "closed",
]

EXPERT_SPECIALIZATIONS: List[str] = [
    "Crop disease management",
    "Plant protection",
    "Soil health",
    "Irrigation",
    "Horticulture",
    "Organic farming",
    "Pest management",
    "Agricultural economics",
]


def _strip_opt(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


class ExpertApplyRequest(BaseModel):
    """Application by a user to register an agricultural expert profile (starts pending approval)."""

    full_name: str = Field(..., min_length=2, max_length=120)
    specialization: str = Field(..., min_length=2, max_length=100)
    experience_years: int = Field(default=0, ge=0, le=70)
    qualifications: Optional[str] = Field(default=None, max_length=250)
    location: str = Field(..., min_length=2, max_length=160)
    consultation_method: ConsultationMethod = "online"
    bio: Optional[str] = Field(default=None, max_length=800)

    @field_validator("full_name", "specialization", "location")
    @classmethod
    def strip_req(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Field must contain at least 2 characters")
        return cleaned

    @field_validator("qualifications", "bio", mode="before")
    @classmethod
    def strip_opt(cls, value: Optional[str]) -> Optional[str]:
        return _strip_opt(value)


class ExpertAdminRegisterRequest(ExpertApplyRequest):
    """Admin-verified expert registration."""

    user_id: Optional[UUID] = None
    qualifications_verified: bool = True
    availability_status: AvailabilityStatus = "available"


class ExpertApprovalRequest(BaseModel):
    """Admin action to approve, reject, or suspend an expert application."""

    approval_status: ApprovalStatus
    qualifications_verified: Optional[bool] = None


class ExpertAvailabilityUpdateRequest(BaseModel):
    """Approved expert updating their own availability and consultation mode."""

    availability_status: AvailabilityStatus
    consultation_method: Optional[ConsultationMethod] = None
    bio: Optional[str] = Field(default=None, max_length=800)


class ExpertProfileResponse(BaseModel):
    """Serialized expert profile for directory and admin views."""

    id: UUID
    user_id: Optional[UUID] = None
    full_name: str
    specialization: str
    experience_years: int
    qualifications: Optional[str] = None
    qualifications_verified: bool
    location: str
    consultation_method: ConsultationMethod
    availability_status: AvailabilityStatus
    bio: Optional[str] = None
    approval_status: ApprovalStatus
    approved_at: Optional[datetime] = None
    created_at: datetime


class ExpertDirectoryResponse(BaseModel):
    """Public/farmer directory of approved experts (never includes fake entries)."""

    items: List[ExpertProfileResponse]
    total: int
    specializations: List[str]
    empty_message: Optional[str] = None


class ExpertIdentityResponse(BaseModel):
    """Current authenticated user's Expert Connect role & profile state."""

    account_role: Literal["farmer", "expert", "admin"]
    is_admin: bool
    is_approved_expert: bool
    expert_profile: Optional[ExpertProfileResponse] = None


class ConsultationResponseItem(BaseModel):
    """Single message/response on a consultation request."""

    id: UUID
    request_id: UUID
    responder_user_id: UUID
    responder_name: Optional[str] = None
    responder_role: Literal["expert", "farmer", "admin"]
    message: str
    recommendations: Optional[str] = None
    created_at: datetime


class ConsultationRequestResponse(BaseModel):
    """Serialized private consultation request with expert/crop metadata & response thread."""

    id: UUID
    farmer_id: UUID
    farmer_name: Optional[str] = None
    expert_id: Optional[UUID] = None
    expert_name: Optional[str] = None
    farm_id: Optional[UUID] = None
    farm_name: Optional[str] = None
    crop_id: Optional[UUID] = None
    crop_name: Optional[str] = None
    specialization: str
    title: str
    problem_description: str
    preferred_method: ConsultationMethod
    status: ConsultationStatus
    has_attachment: bool = False
    attachment_filename: Optional[str] = None
    assigned_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    responses: List[ConsultationResponseItem] = []


class ConsultationListResponse(BaseModel):
    """List of consultation requests visible to the caller."""

    items: List[ConsultationRequestResponse]
    total: int


class ConsultationAssignRequest(BaseModel):
    """Admin assigning a request to an approved expert."""

    expert_id: UUID


class ConsultationStatusUpdateRequest(BaseModel):
    """Status update on a consultation request."""

    status: ConsultationStatus


class ConsultationReplyRequest(BaseModel):
    """Submit a response or advice to a consultation request."""

    message: str = Field(..., min_length=2, max_length=2000)
    recommendations: Optional[str] = Field(default=None, max_length=2000)
    next_status: Optional[ConsultationStatus] = None

    @field_validator("message")
    @classmethod
    def strip_msg(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Response message must contain at least 2 characters")
        return cleaned

    @field_validator("recommendations", mode="before")
    @classmethod
    def strip_rec(cls, value: Optional[str]) -> Optional[str]:
        return _strip_opt(value)


class ExpertAdminOverviewResponse(BaseModel):
    """Admin overview of all expert applications/profiles and consultation requests."""

    experts: List[ExpertProfileResponse]
    consultations: List[ConsultationRequestResponse]

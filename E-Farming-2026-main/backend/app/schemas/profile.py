from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.core.languages import LanguageCode
from app.schemas.farm import FarmCreateRequest, FarmResponse

FarmerCategory = Literal["marginal", "small", "semi_medium", "medium", "large"]


def _strip_optional(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


class UserProfileResponse(BaseModel):
    """Authenticated farmer profile returned from GET / PUT /profile."""

    id: UUID
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    preferred_language: LanguageCode
    state: str
    district: Optional[str] = None
    taluk: Optional[str] = None
    village: Optional[str] = None
    agro_climatic_zone: Optional[str] = None
    farming_experience_years: Optional[int] = None
    farmer_category: Optional[FarmerCategory] = None
    onboarding_completed: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserProfileUpdateRequest(BaseModel):
    """Request schema for creating or updating the authenticated farmer's profile."""

    full_name: str = Field(..., min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=20)
    preferred_language: LanguageCode = "en"
    state: str = Field(default="Karnataka", min_length=2, max_length=80)
    district: str = Field(..., min_length=2, max_length=80)
    taluk: Optional[str] = Field(default=None, max_length=80)
    village: str = Field(..., min_length=2, max_length=120)
    agro_climatic_zone: Optional[str] = Field(default=None, max_length=120)
    farming_experience_years: int = Field(..., ge=0, le=90)
    farmer_category: Optional[FarmerCategory] = None

    @field_validator("full_name", "state", "district", "village")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Must contain at least 2 characters")
        return cleaned

    @field_validator("phone", "taluk", "agro_climatic_zone", mode="before")
    @classmethod
    def strip_opt(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class FarmerOnboardingRequest(BaseModel):
    """Combined onboarding payload capturing farmer profile and initial farm details."""

    profile: UserProfileUpdateRequest
    farm: FarmCreateRequest


class FarmerOnboardingResponse(BaseModel):
    """Response returned after completing farmer onboarding."""

    profile: UserProfileResponse
    farm: FarmResponse

from datetime import date, datetime
from decimal import Decimal
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

CropSeason = Literal["Kharif", "Rabi", "Summer", "Perennial"]
CropStatus = Literal["planned", "active", "harvested", "failed"]
ActivityType = Literal[
    "sowing",
    "irrigation",
    "fertilizer",
    "weeding",
    "pest_control",
    "harvest",
    "inspection",
    "other",
]
ActivityStatus = Literal["scheduled", "in_progress", "completed", "skipped"]


def _strip_optional(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


class CropCatalogEntry(BaseModel):
    """Verified ICAR/UAS Karnataka priority crop catalog entry."""

    crop_name: str
    scientific_name: str
    source_authority: str
    recommended_seasons: List[CropSeason]
    recommended_varieties: List[str]
    lifecycle_stages: List[str]
    notes: str


class CropCatalogResponse(BaseModel):
    """Catalog of supported priority crops and explicit agronomic limitations."""

    items: List[CropCatalogEntry]
    limitation_notice: str


class CropSupportAdvisory(BaseModel):
    """Verification metadata and limitation notice attached to a farmer's crop."""

    crop_supported: bool
    variety_verified: bool
    source_authority: Optional[str] = None
    lifecycle_stages: List[str] = []
    limitation_notice: str


class CropCreateRequest(BaseModel):
    """Request schema for adding a crop to a farmer-owned farm."""

    farm_id: UUID
    crop_name: str = Field(..., min_length=2, max_length=100)
    variety: Optional[str] = Field(default=None, max_length=120)
    season: CropSeason
    sowing_date: date
    expected_harvest_date: Optional[date] = None
    planted_area_acres: Decimal = Field(..., gt=0, le=10000)
    growth_stage: str = Field(default="sowing", min_length=2, max_length=100)
    status: CropStatus = "active"
    expected_yield_quintals: Optional[Decimal] = Field(default=None, ge=0, le=100000)
    notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("crop_name", "growth_stage")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Must contain at least 2 characters")
        return cleaned

    @field_validator("variety", "notes", mode="before")
    @classmethod
    def strip_opt(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @model_validator(mode="after")
    def validate_dates(self) -> "CropCreateRequest":
        if self.expected_harvest_date and self.expected_harvest_date < self.sowing_date:
            raise ValueError("expected_harvest_date cannot be earlier than sowing_date")
        return self


class CropUpdateRequest(BaseModel):
    """Request schema for updating an existing crop cycle."""

    crop_name: str = Field(..., min_length=2, max_length=100)
    variety: Optional[str] = Field(default=None, max_length=120)
    season: CropSeason
    sowing_date: date
    expected_harvest_date: Optional[date] = None
    actual_harvest_date: Optional[date] = None
    planted_area_acres: Decimal = Field(..., gt=0, le=10000)
    growth_stage: str = Field(..., min_length=2, max_length=100)
    status: CropStatus
    expected_yield_quintals: Optional[Decimal] = Field(default=None, ge=0, le=100000)
    notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("crop_name", "growth_stage")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Must contain at least 2 characters")
        return cleaned

    @field_validator("variety", "notes", mode="before")
    @classmethod
    def strip_opt(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @model_validator(mode="after")
    def validate_dates(self) -> "CropUpdateRequest":
        if self.expected_harvest_date and self.expected_harvest_date < self.sowing_date:
            raise ValueError("expected_harvest_date cannot be earlier than sowing_date")
        if self.actual_harvest_date and self.actual_harvest_date < self.sowing_date:
            raise ValueError("actual_harvest_date cannot be earlier than sowing_date")
        return self


class CropResponse(BaseModel):
    """Serialized crop record with farm name and verified agricultural support metadata."""

    id: UUID
    user_id: UUID
    farm_id: UUID
    farm_name: Optional[str] = None
    crop_name: str
    variety: Optional[str] = None
    season: CropSeason
    sowing_date: date
    expected_harvest_date: Optional[date] = None
    actual_harvest_date: Optional[date] = None
    planted_area_acres: Decimal
    growth_stage: str
    status: CropStatus
    expected_yield_quintals: Optional[Decimal] = None
    notes: Optional[str] = None
    support_advisory: CropSupportAdvisory
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CropListResponse(BaseModel):
    """List of farmer-owned crop records."""

    items: List[CropResponse]
    total: int


class CropActivityCreateRequest(BaseModel):
    """Request schema for scheduling or logging a farming activity."""

    crop_id: UUID
    activity_type: ActivityType
    title: str = Field(..., min_length=2, max_length=160)
    description: Optional[str] = Field(default=None, max_length=1000)
    scheduled_date: date
    status: ActivityStatus = "scheduled"

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Title must contain at least 2 characters")
        return cleaned

    @field_validator("description", mode="before")
    @classmethod
    def strip_desc(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class CropActivityUpdateRequest(BaseModel):
    """Request schema for updating or completing a farming activity."""

    activity_type: ActivityType
    title: str = Field(..., min_length=2, max_length=160)
    description: Optional[str] = Field(default=None, max_length=1000)
    scheduled_date: date
    status: ActivityStatus

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Title must contain at least 2 characters")
        return cleaned

    @field_validator("description", mode="before")
    @classmethod
    def strip_desc(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class CropActivityResponse(BaseModel):
    """Serialized farming activity record."""

    id: UUID
    user_id: UUID
    crop_id: UUID
    crop_name: Optional[str] = None
    farm_id: Optional[UUID] = None
    farm_name: Optional[str] = None
    activity_type: ActivityType
    title: str
    description: Optional[str] = None
    scheduled_date: date
    completed_at: Optional[datetime] = None
    status: ActivityStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CropActivityListResponse(BaseModel):
    """List of farmer-owned crop activities."""

    items: List[CropActivityResponse]
    total: int

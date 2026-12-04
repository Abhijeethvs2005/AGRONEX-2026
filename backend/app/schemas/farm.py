from datetime import datetime
from decimal import Decimal
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

AreaUnit = Literal["acres", "hectares", "guntas"]
IrrigationType = Literal["rainfed", "canal", "borewell", "drip", "sprinkler", "mixed"]

AREA_TO_ACRES_MULTIPLIER = {
    "acres": Decimal("1"),
    "hectares": Decimal("2.47105"),
    "guntas": Decimal("0.025"),
}


def compute_area_acres(land_area: Decimal, area_unit: AreaUnit) -> Decimal:
    """Convert land area in acres/hectares/guntas into standardized acres."""
    multiplier = AREA_TO_ACRES_MULTIPLIER[area_unit]
    return (land_area * multiplier).quantize(Decimal("0.0001"))


def _strip_optional(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


class FarmCreateRequest(BaseModel):
    """Request schema for creating a farm parcel."""

    name: str = Field(..., min_length=2, max_length=120)
    land_area: Decimal = Field(..., gt=0, le=10000)
    area_unit: AreaUnit = "acres"
    location: str = Field(..., min_length=2, max_length=200)
    district: Optional[str] = Field(default=None, max_length=80)
    taluk: Optional[str] = Field(default=None, max_length=80)
    village: Optional[str] = Field(default=None, max_length=120)
    survey_number: Optional[str] = Field(default=None, max_length=60)
    agro_climatic_zone: Optional[str] = Field(default=None, max_length=120)
    soil_type: Optional[str] = Field(default=None, max_length=80)
    irrigation_type: IrrigationType = "rainfed"
    latitude: Optional[Decimal] = Field(default=None, ge=-90, le=90)
    longitude: Optional[Decimal] = Field(default=None, ge=-180, le=180)

    @field_validator("name", "location")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Must contain at least 2 characters")
        return cleaned

    @field_validator(
        "district",
        "taluk",
        "village",
        "survey_number",
        "agro_climatic_zone",
        "soil_type",
        mode="before",
    )
    @classmethod
    def strip_opt(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @model_validator(mode="after")
    def validate_coordinates_pair(self) -> "FarmCreateRequest":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together")
        return self


class FarmUpdateRequest(FarmCreateRequest):
    """Request schema for updating a farm parcel."""

    is_active: bool = True


class FarmResponse(BaseModel):
    """Serialized farm parcel response."""

    id: UUID
    user_id: UUID
    name: str
    survey_number: Optional[str] = None
    location: Optional[str] = None
    district: str
    taluk: str
    village: Optional[str] = None
    agro_climatic_zone: Optional[str] = None
    land_area: Decimal
    area_unit: AreaUnit
    area_acres: Decimal
    soil_type: Optional[str] = None
    irrigation_type: IrrigationType
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class FarmListResponse(BaseModel):
    """Paginated list of farmer-owned farms."""

    items: List[FarmResponse]
    total: int

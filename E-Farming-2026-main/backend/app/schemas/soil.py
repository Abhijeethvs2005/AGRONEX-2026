from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


class MicronutrientsPayload(BaseModel):
    """Soil Health Card secondary & micronutrient parameters (ppm / mg/kg)."""

    sulphur_ppm: Optional[Decimal] = Field(default=None, ge=0, le=10000)
    zinc_ppm: Optional[Decimal] = Field(default=None, ge=0, le=1000)
    iron_ppm: Optional[Decimal] = Field(default=None, ge=0, le=5000)
    boron_ppm: Optional[Decimal] = Field(default=None, ge=0, le=500)
    copper_ppm: Optional[Decimal] = Field(default=None, ge=0, le=500)
    manganese_ppm: Optional[Decimal] = Field(default=None, ge=0, le=5000)


class SoilRecordCreateRequest(BaseModel):
    """Request schema for recording a farmer's soil test / Soil Health Card entry."""

    farm_id: UUID
    sample_date: date
    soil_health_card_number: Optional[str] = Field(default=None, max_length=80)
    ph_level: Optional[Decimal] = Field(default=None, ge=0, le=14)
    ec_ds_m: Optional[Decimal] = Field(default=None, ge=0, le=100)
    organic_carbon_pct: Optional[Decimal] = Field(default=None, ge=0, le=100)
    nitrogen_kg_ha: Optional[Decimal] = Field(default=None, ge=0, le=10000)
    phosphorus_kg_ha: Optional[Decimal] = Field(default=None, ge=0, le=10000)
    potassium_kg_ha: Optional[Decimal] = Field(default=None, ge=0, le=10000)
    moisture_pct: Optional[Decimal] = Field(default=None, ge=0, le=100)
    micronutrients: Optional[MicronutrientsPayload] = None
    lab_source: Optional[str] = Field(default=None, max_length=160)
    recommendations: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("soil_health_card_number", "lab_source", "recommendations", mode="before")
    @classmethod
    def strip_opt(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None

    @model_validator(mode="after")
    def require_at_least_one_measurement(self) -> "SoilRecordCreateRequest":
        has_micro = bool(
            self.micronutrients
            and any(v is not None for v in self.micronutrients.model_dump().values())
        )
        has_core = any(
            v is not None
            for v in (
                self.ph_level,
                self.ec_ds_m,
                self.organic_carbon_pct,
                self.nitrogen_kg_ha,
                self.phosphorus_kg_ha,
                self.potassium_kg_ha,
                self.moisture_pct,
            )
        )
        if not has_core and not has_micro:
            raise ValueError("Enter at least one soil measurement parameter")
        return self


class SoilParameterInterpretation(BaseModel):
    """Interpretation of a single soil parameter against SHC reference ranges."""

    parameter: str
    label: str
    value: float
    unit: str
    rating: str
    tone: Literal["success", "warning", "error", "neutral"]
    reference_range: str
    explanation: str


class SoilRecordResponse(BaseModel):
    """Serialized soil record with SHC interpretation and source attribution."""

    id: UUID
    user_id: UUID
    farm_id: UUID
    farm_name: Optional[str] = None
    sample_date: date
    soil_health_card_number: Optional[str] = None
    ph_level: Optional[Decimal] = None
    ec_ds_m: Optional[Decimal] = None
    organic_carbon_pct: Optional[Decimal] = None
    nitrogen_kg_ha: Optional[Decimal] = None
    phosphorus_kg_ha: Optional[Decimal] = None
    potassium_kg_ha: Optional[Decimal] = None
    moisture_pct: Optional[Decimal] = None
    micronutrients: Optional[Dict[str, Any]] = None
    lab_source: Optional[str] = None
    recommendations: Optional[str] = None
    interpretations: List[SoilParameterInterpretation] = []
    source_attribution: str
    dosage_disclaimer: str
    created_at: datetime
    updated_at: datetime


class SoilRecordListResponse(BaseModel):
    """List of farmer-owned historical soil records."""

    items: List[SoilRecordResponse]
    total: int


class SoilReferenceRow(BaseModel):
    """Single row in the Soil Health Card reference guide."""

    parameter: str
    unit: str
    low_or_deficient: str
    medium_or_normal: str
    high_or_excess: str


class SoilReferenceGuideResponse(BaseModel):
    """Official Soil Health Card reference ranges and dosage disclaimer."""

    source_attribution: str
    dosage_disclaimer: str
    rows: List[SoilReferenceRow]

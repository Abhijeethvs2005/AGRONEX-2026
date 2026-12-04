from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel


class DatasetAttributionItem(BaseModel):
    """Dataset license, attribution, coverage, and limitation metadata."""

    name: str
    license: str
    attribution: str
    coverage: str
    limitations: str


class CropDoctorModelInfoResponse(BaseModel):
    """Honest status of AI Crop Doctor model training, evaluation, and dataset limits."""

    model_trained: bool
    model_version: Optional[str] = None
    evaluation_metrics: Optional[Dict[str, Any]] = None
    status_message: str
    supported_dataset_crops: List[str]
    unsupported_karnataka_crops: List[str]
    datasets: List[DatasetAttributionItem]
    diagnosis_disclaimer: str


class DiseasePredictionCandidate(BaseModel):
    """Candidate disease classification output with confidence score."""

    condition: str
    confidence: float


class PreprocessedImageSummary(BaseModel):
    """Validated and preprocessed image metadata."""

    original_filename: str
    format: str
    original_width: int
    original_height: int
    preprocessed_size: str
    file_size_bytes: int
    sha256: str


class CropDoctorAnalysisResponse(BaseModel):
    """Response returned by POST /api/v1/crop-doctor/analyze."""

    record_id: UUID
    crop_name: str
    supported_crop: bool
    model_trained: bool
    status: Literal["pending", "analyzed", "model_not_trained", "unsupported_crop", "failed"]
    image_summary: PreprocessedImageSummary
    predicted_condition: Optional[str] = None
    confidence_score: Optional[Decimal] = None
    predictions: List[DiseasePredictionCandidate] = []
    educational_guidance: str
    limitations_note: str
    expert_consultation_recommended: bool = True
    diagnosis_disclaimer: str
    created_at: datetime


class CropHealthRecordSummary(BaseModel):
    """Saved scan record returned in GET /api/v1/crop-doctor/records."""

    id: UUID
    farm_id: Optional[UUID] = None
    crop_id: Optional[UUID] = None
    crop_name: str
    original_filename: Optional[str] = None
    supported_crop: bool
    predicted_condition: Optional[str] = None
    confidence_score: Optional[Decimal] = None
    advisory_summary: Optional[str] = None
    limitations_note: Optional[str] = None
    predictions: List[DiseasePredictionCandidate] = []
    model_version: Optional[str] = None
    status: str
    created_at: datetime


class CropHealthRecordListResponse(BaseModel):
    """List of farmer-owned crop health scan records."""

    items: List[CropHealthRecordSummary]
    total: int

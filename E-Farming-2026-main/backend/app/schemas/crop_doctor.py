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
    """Honest status of AI Crop Doctor model training, vision screening, and dataset limits."""

    model_trained: bool
    model_version: Optional[str] = None
    analysis_engine: str = "unconfigured"
    vision_ai_configured: bool = False
    local_model_trained: bool = False
    evaluation_metrics: Optional[Dict[str, Any]] = None
    status_message: str
    supported_dataset_crops: List[str]
    unsupported_karnataka_crops: List[str]
    datasets: List[DatasetAttributionItem]
    diagnosis_disclaimer: str


class DiseasePredictionCandidate(BaseModel):
    """Candidate disease classification output with optional calibrated confidence score."""

    condition: str
    confidence: Optional[float] = None


class PreprocessedImageSummary(BaseModel):
    """Validated and preprocessed image metadata."""

    original_filename: str
    format: str
    original_width: int
    original_height: int
    preprocessed_size: str
    file_size_bytes: int
    sha256: str


class ImageQualityAssessment(BaseModel):
    """Objective pixel-level image quality diagnostics before and after visual analysis."""

    quality_status: Literal["good", "marginal", "poor"]
    issues: List[str] = []
    retry_recommended: bool = False
    metrics: Dict[str, Any] = {}


class StructuredCropDiagnosis(BaseModel):
    """Structured plant health screening returned by AI Vision."""

    is_plant_visible: bool = True
    visual_quality: Literal["clear", "slightly_unclear", "blurry", "too_dark", "overexposed", "too_distant", "obstructed", "blank"] = "clear"
    identified_crop: str
    crop_matches_selection: Optional[bool] = None
    condition_category: Literal[
        "healthy",
        "disease",
        "pest_damage",
        "nutrient_deficiency",
        "environmental_stress",
        "uncertain",
        "non_plant",
    ]
    primary_condition: str
    evidence_strength: Literal["high", "moderate", "low", "insufficient"]
    is_uncertain: bool = False
    is_ai_generated_screening: bool = True
    visible_symptoms: List[str] = []
    diagnostic_reasoning: str = ""
    possible_causes: List[str] = []
    alternative_possibilities: List[str] = []
    prevention_methods: List[str] = []
    management_recommendations: List[str] = []
    additional_info_needed: List[str] = []
    expert_consultation_note: str = ""


class CropDoctorAnalysisResponse(BaseModel):
    """Response returned by POST /api/v1/crop-doctor/analyze."""

    record_id: UUID
    crop_name: str
    supported_crop: bool
    model_trained: bool
    analysis_engine: Optional[str] = None
    status: Literal["pending", "analyzed", "model_not_trained", "unsupported_crop", "failed"]
    image_summary: PreprocessedImageSummary
    quality_assessment: Optional[ImageQualityAssessment] = None
    predicted_condition: Optional[str] = None
    confidence_score: Optional[Decimal] = None
    predictions: List[DiseasePredictionCandidate] = []
    diagnosis: Optional[StructuredCropDiagnosis] = None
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
    diagnosis: Optional[StructuredCropDiagnosis] = None
    quality_assessment: Optional[ImageQualityAssessment] = None
    model_version: Optional[str] = None
    status: str
    created_at: datetime


class CropHealthRecordListResponse(BaseModel):
    """List of farmer-owned crop health scan records."""

    items: List[CropHealthRecordSummary]
    total: int

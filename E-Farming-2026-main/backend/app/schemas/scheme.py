from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

SchemeType = Literal["central", "state"]
SchemeStatus = Literal["active", "upcoming", "closed", "requires_confirmation"]
EligibilityResultStatus = Literal[
    "likely_eligible",
    "additional_info_required",
    "likely_not_eligible",
    "verification_required",
]


class SchemeFAQ(BaseModel):
    """Frequently asked question for a government agricultural scheme."""

    question: str
    answer: str


class GovernmentSchemeSummary(BaseModel):
    """Summary card representation of a government agricultural scheme."""

    id: UUID
    slug: str
    scheme_name: str
    scheme_code: Optional[str] = None
    scheme_type: SchemeType
    category: str
    crop_categories: List[str] = []
    farming_categories: List[str] = []
    landholding_categories: List[str] = []
    short_description: str
    benefits: str
    benefit_highlights: List[str] = []
    eligibility_criteria: str
    official_url: str
    status: SchemeStatus
    status_note: Optional[str] = None
    application_deadline: Optional[str] = None
    profile_match: bool = False
    profile_match_reasons: List[str] = []
    last_verified_at: Optional[datetime] = None


class GovernmentSchemeDetail(GovernmentSchemeSummary):
    """Full scheme specification including objectives, documents, process, and FAQs."""

    description: str
    objectives: List[str] = []
    required_documents: List[str] = []
    application_process: List[str] = []
    faqs: List[SchemeFAQ] = []
    eligibility_rules: Dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime


class SchemesOverviewStats(BaseModel):
    """Dashboard summary counts across all schemes and farmer profile matches."""

    total_schemes: int
    central_schemes: int
    state_schemes: int
    matching_profile_count: int


class SchemeListResponse(BaseModel):
    """Response returned by GET /api/v1/schemes."""

    items: List[GovernmentSchemeSummary]
    total: int
    stats: SchemesOverviewStats


class SchemeCategoriesResponse(BaseModel):
    """Filter facet values returned by GET /api/v1/schemes/categories."""

    scheme_types: List[str]
    categories: List[str]
    crop_categories: List[str]
    farming_categories: List[str]
    landholding_categories: List[str]
    statuses: List[str]


class FarmerEligibilityPrefill(BaseModel):
    """Existing AGRONEX profile and farm data pre-populated for the eligibility checker."""

    state: Optional[str] = None
    district: Optional[str] = None
    taluk: Optional[str] = None
    landholding_acres: Optional[float] = None
    landholding_category: Optional[str] = None
    crop_types: List[str] = []
    irrigation_available: Optional[bool] = None
    irrigation_types: List[str] = []
    missing_fields: List[str] = []


class SchemeEligibilityCheckRequest(BaseModel):
    """Input payload for POST /api/v1/schemes/check-eligibility."""

    scheme_id: Optional[UUID] = None
    district: Optional[str] = Field(default=None, max_length=120)
    taluk: Optional[str] = Field(default=None, max_length=120)
    state: Optional[str] = Field(default=None, max_length=80)
    landholding_acres: Optional[float] = Field(default=None, ge=0)
    landholding_category: Optional[str] = Field(default=None, max_length=40)
    ownership_status: Optional[Literal["owner", "tenant", "sharecropper", "other"]] = None
    crop_type: Optional[str] = Field(default=None, max_length=150)
    farming_category: Optional[str] = Field(default=None, max_length=80)
    irrigation_available: Optional[bool] = None
    has_fruits_id: Optional[bool] = None
    is_cooperative_member: Optional[bool] = None
    additional_notes: Optional[str] = Field(default=None, max_length=500)
    use_ai_guidance: bool = True


class SchemeEvaluationItem(BaseModel):
    """Individual scheme eligibility result combining deterministic rules and AI explanation."""

    check_id: Optional[UUID] = None
    scheme_id: UUID
    scheme_name: str
    scheme_type: SchemeType
    status_label: Literal[
        "Likely Eligible",
        "Additional Information Required",
        "Likely Not Eligible",
        "Eligibility Verification Required",
    ]
    eligibility_status: EligibilityResultStatus
    explanation: str
    matched_criteria: List[str] = []
    missing_requirements: List[str] = []
    required_documents: List[str] = []
    official_url: str
    ai_guidance_used: bool = False
    disclaimer: str


class SchemeEligibilityCheckResponse(BaseModel):
    """Response returned by POST /api/v1/schemes/check-eligibility."""

    evaluated_inputs: Dict[str, Any]
    prefilled_from_profile: List[str] = []
    results: List[SchemeEvaluationItem]
    preliminary_notice: str


class SavedEligibilityCheckRecord(BaseModel):
    """Saved eligibility check history item returned by GET /api/v1/schemes/my-eligibility."""

    id: UUID
    scheme_id: UUID
    scheme_name: str
    scheme_type: SchemeType
    official_url: str
    eligibility_status: EligibilityResultStatus
    status_label: str
    farmer_inputs: Dict[str, Any]
    eligibility_explanation: str
    matched_criteria: List[str] = []
    missing_requirements: List[str] = []
    ai_guidance_used: bool
    created_at: datetime


class MyEligibilityResponse(BaseModel):
    """User-isolated eligibility history response."""

    items: List[SavedEligibilityCheckRecord]
    total: int
    profile_prefill: FarmerEligibilityPrefill


class RskGuidanceResponse(BaseModel):
    """Official Karnataka Raitha Samparka Kendra (RSK) guidance and directory links."""

    selected_district: Optional[str] = None
    selected_taluk: Optional[str] = None
    available_districts: List[str]
    taluks_for_district: List[str]
    department_name: str
    official_portal_url: str
    fruits_portal_url: str
    samrakshane_portal_url: str
    raitha_call_center_helpline: str
    directorate_address: str
    directorate_phones: List[str]
    directorate_emails: List[str]
    standard_rsk_services: List[str]
    verification_disclaimer: str

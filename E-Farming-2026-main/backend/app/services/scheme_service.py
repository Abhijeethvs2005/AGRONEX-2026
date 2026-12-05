import json
import uuid
from typing import Any, Dict, List, Optional, Sequence, Tuple

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.core.schemes_catalog import (
    INITIAL_GOVERNMENT_SCHEMES,
    KARNATAKA_TALUKS_BY_DISTRICT,
    RSK_REFERENCE_INFO,
)
from app.core.security import AuthenticatedUser
from app.models.crop import Crop
from app.models.farm import Farm
from app.models.scheme import GovernmentScheme, SchemeEligibilityCheck
from app.models.user_profile import UserProfile
from app.rag.llm import GEMINI_API_BASE, _extract_response_text
from app.repositories.base import UserOwnedRepository
from app.schemas.scheme import (
    FarmerEligibilityPrefill,
    GovernmentSchemeDetail,
    GovernmentSchemeSummary,
    MyEligibilityResponse,
    RskGuidanceResponse,
    SavedEligibilityCheckRecord,
    SchemeCategoriesResponse,
    SchemeEligibilityCheckRequest,
    SchemeEligibilityCheckResponse,
    SchemeEvaluationItem,
    SchemeFAQ,
    SchemeListResponse,
    SchemesOverviewStats,
)

logger = get_logger(__name__)

STATUS_LABELS: Dict[str, str] = {
    "likely_eligible": "Likely Eligible",
    "additional_info_required": "Additional Information Required",
    "likely_not_eligible": "Likely Not Eligible",
    "verification_required": "Eligibility Verification Required",
}

PRELIMINARY_NOTICE = (
    "Preliminary guidance only: AGRONEX compares your inputs against documented scheme rules. "
    "Final eligibility and approval are determined exclusively by the concerned Government department, bank, or Raitha Samparka Kendra (RSK)."
)


def _infer_landholding_category(acres: Optional[float]) -> Optional[str]:
    if acres is None or acres <= 0:
        return None
    if acres < 2.5:
        return "marginal"
    if acres < 5.0:
        return "small"
    if acres < 10.0:
        return "semi_medium"
    if acres < 25.0:
        return "medium"
    return "large"


def ensure_schemes_seeded(db: Session) -> int:
    """Idempotently seed the verified Central and Karnataka schemes catalog."""
    existing_slugs = set(db.scalars(select(GovernmentScheme.slug)).all())
    added = 0
    for item in INITIAL_GOVERNMENT_SCHEMES:
        if item["slug"] in existing_slugs:
            continue
        db.add(GovernmentScheme(**item))
        added += 1
    if added > 0:
        db.commit()
    return added


def get_farmer_eligibility_prefill(user_uuid: uuid.UUID, db: Session) -> FarmerEligibilityPrefill:
    """Collect existing profile, farm, and crop details for the authenticated farmer."""
    profile = db.get(UserProfile, user_uuid)
    farms = list(
        db.scalars(select(Farm).where(Farm.user_id == user_uuid, Farm.is_active == True)).all()  # noqa: E712
    )
    crops = list(
        db.scalars(select(Crop).where(Crop.user_id == user_uuid).order_by(Crop.sowing_date.desc()).limit(25)).all()
    )

    state = profile.state if profile and profile.state else "Karnataka"
    district = (profile.district if profile and profile.district else None) or (
        farms[0].district if farms else None
    )
    taluk = (profile.taluk if profile and profile.taluk else None) or (
        farms[0].taluk if farms else None
    )

    total_acres = round(sum(float(f.area_acres) for f in farms), 2) if farms else None
    land_category = (
        profile.farmer_category
        if profile and profile.farmer_category
        else _infer_landholding_category(total_acres)
    )

    crop_types = list(dict.fromkeys([c.crop_name for c in crops if c.crop_name]))
    irrigation_types = list(dict.fromkeys([f.irrigation_type for f in farms if f.irrigation_type]))
    irrigation_available: Optional[bool] = None
    if irrigation_types:
        irrigation_available = any(t != "rainfed" for t in irrigation_types)

    missing: List[str] = []
    if not district:
        missing.append("district")
    if not taluk:
        missing.append("taluk")
    if total_acres is None:
        missing.append("landholding_acres")
    if not crop_types:
        missing.append("crop_type")
    if irrigation_available is None:
        missing.append("irrigation_available")
    # Ownership/tenancy and farming category are not stored in core profile/farm models
    missing.extend(["ownership_status", "farming_category"])

    return FarmerEligibilityPrefill(
        state=state,
        district=district,
        taluk=taluk,
        landholding_acres=total_acres,
        landholding_category=land_category,
        crop_types=crop_types,
        irrigation_available=irrigation_available,
        irrigation_types=irrigation_types,
        missing_fields=missing,
    )


def _compute_profile_match(
    scheme: GovernmentScheme, prefill: FarmerEligibilityPrefill
) -> Tuple[bool, List[str]]:
    """Determine if a scheme aligns with the farmer's saved profile/farms without claiming official approval."""
    if scheme.status == "closed":
        return False, []

    reasons: List[str] = []
    rules = scheme.eligibility_rules or {}

    if rules.get("state_required") and prefill.state:
        if prefill.state.strip().lower() != str(rules["state_required"]).strip().lower():
            return False, []
        reasons.append(f"Available in {prefill.state}")

    if prefill.landholding_category and scheme.landholding_categories:
        if prefill.landholding_category in scheme.landholding_categories:
            reasons.append(f"Covers {prefill.landholding_category.replace('_', ' ')} landholdings")

    crop_keywords = [k.lower() for k in rules.get("crop_keywords", [])]
    if crop_keywords:
        matched_crop = next(
            (c for c in prefill.crop_types if any(kw in c.lower() for kw in crop_keywords)),
            None,
        )
        if matched_crop:
            reasons.append(f"Matches your crop ({matched_crop})")
        else:
            # Crop-specific scheme does not match farmer's current crops
            return False, []
    elif "All Crops" in (scheme.crop_categories or []):
        reasons.append("Covers all crops")

    if prefill.irrigation_available is False and any(
        f in (scheme.farming_categories or []) for f in ("rainfed", "dryland")
    ):
        reasons.append("Supports rainfed/dryland farms")
    elif prefill.irrigation_available is True and rules.get("requires_water_source"):
        reasons.append("Matches irrigated/water-source farm")

    return len(reasons) > 0, reasons


def _to_scheme_summary(
    scheme: GovernmentScheme, prefill: FarmerEligibilityPrefill
) -> GovernmentSchemeSummary:
    matched, reasons = _compute_profile_match(scheme, prefill)
    return GovernmentSchemeSummary(
        id=scheme.id,
        slug=scheme.slug,
        scheme_name=scheme.scheme_name,
        scheme_code=scheme.scheme_code,
        scheme_type=scheme.scheme_type,  # type: ignore[arg-type]
        category=scheme.category,
        crop_categories=list(scheme.crop_categories or []),
        farming_categories=list(scheme.farming_categories or []),
        landholding_categories=list(scheme.landholding_categories or []),
        short_description=scheme.short_description,
        benefits=scheme.benefits,
        benefit_highlights=list(scheme.benefit_highlights or []),
        eligibility_criteria=scheme.eligibility_criteria,
        official_url=scheme.official_url,
        status=scheme.status,  # type: ignore[arg-type]
        status_note=scheme.status_note,
        application_deadline=scheme.application_deadline,
        profile_match=matched,
        profile_match_reasons=reasons,
        last_verified_at=scheme.last_verified_at,
    )


def list_schemes_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    q: Optional[str] = None,
    scheme_type: Optional[str] = None,
    crop_category: Optional[str] = None,
    farming_category: Optional[str] = None,
    landholding_category: Optional[str] = None,
    status_filter: Optional[str] = None,
    profile_match_only: bool = False,
) -> SchemeListResponse:
    """List verified government schemes with search, multi-facet filters, and farmer profile matching."""
    ensure_schemes_seeded(db)
    user_uuid = uuid.UUID(current_user.user_id)
    prefill = get_farmer_eligibility_prefill(user_uuid, db)

    all_schemes = list(
        db.scalars(
            select(GovernmentScheme).order_by(
                GovernmentScheme.scheme_type.asc(), GovernmentScheme.scheme_name.asc()
            )
        ).all()
    )

    all_summaries = [_to_scheme_summary(s, prefill) for s in all_schemes]
    stats = SchemesOverviewStats(
        total_schemes=len(all_summaries),
        central_schemes=sum(1 for s in all_summaries if s.scheme_type == "central"),
        state_schemes=sum(1 for s in all_summaries if s.scheme_type == "state"),
        matching_profile_count=sum(1 for s in all_summaries if s.profile_match),
    )

    filtered: List[GovernmentSchemeSummary] = []
    q_clean = q.strip().lower() if q else ""
    crop_clean = crop_category.strip().lower() if crop_category else ""
    farming_clean = farming_category.strip().lower() if farming_category else ""
    land_clean = landholding_category.strip().lower() if landholding_category else ""

    for summary in all_summaries:
        if scheme_type and summary.scheme_type != scheme_type.strip().lower():
            continue
        if status_filter and summary.status != status_filter.strip().lower():
            continue
        if profile_match_only and not summary.profile_match:
            continue
        if q_clean:
            haystack = " ".join(
                [
                    summary.scheme_name,
                    summary.scheme_code or "",
                    summary.category,
                    summary.short_description,
                    summary.benefits,
                    " ".join(summary.crop_categories),
                ]
            ).lower()
            if q_clean not in haystack:
                continue
        if crop_clean:
            crops_lower = [c.lower() for c in summary.crop_categories]
            if not any(crop_clean in c or c == "all crops" for c in crops_lower):
                continue
        if farming_clean:
            farm_lower = [f.lower() for f in summary.farming_categories]
            if farming_clean not in farm_lower and "all" not in farm_lower:
                continue
        if land_clean:
            land_lower = [l.lower() for l in summary.landholding_categories]
            if land_clean not in land_lower:
                continue
        filtered.append(summary)

    return SchemeListResponse(items=filtered, total=len(filtered), stats=stats)


def get_scheme_detail_for_user(
    scheme_id: uuid.UUID, current_user: AuthenticatedUser, db: Session
) -> GovernmentSchemeDetail:
    """Fetch complete details for a single government scheme."""
    ensure_schemes_seeded(db)
    scheme = db.get(GovernmentScheme, scheme_id)
    if scheme is None:
        raise NotFoundError("Government scheme not found")

    prefill = get_farmer_eligibility_prefill(uuid.UUID(current_user.user_id), db)
    summary = _to_scheme_summary(scheme, prefill)
    return GovernmentSchemeDetail(
        **summary.model_dump(),
        description=scheme.description,
        objectives=list(scheme.objectives or []),
        required_documents=list(scheme.required_documents or []),
        application_process=list(scheme.application_process or []),
        faqs=[SchemeFAQ(**faq) for faq in (scheme.faqs or [])],
        eligibility_rules=dict(scheme.eligibility_rules or {}),
        created_at=scheme.created_at,
        updated_at=scheme.updated_at,
    )


def get_scheme_categories(db: Session) -> SchemeCategoriesResponse:
    """Return available filter facets derived from the seeded scheme catalog."""
    ensure_schemes_seeded(db)
    schemes = list(db.scalars(select(GovernmentScheme)).all())
    categories = sorted({s.category for s in schemes if s.category})
    crops = sorted({c for s in schemes for c in (s.crop_categories or []) if c})
    farming = sorted({f for s in schemes for f in (s.farming_categories or []) if f != "all"})
    land = ["marginal", "small", "semi_medium", "medium", "large"]
    statuses = ["active", "upcoming", "closed", "requires_confirmation"]
    return SchemeCategoriesResponse(
        scheme_types=["central", "state"],
        categories=categories,
        crop_categories=crops,
        farming_categories=farming,
        landholding_categories=land,
        statuses=statuses,
    )


def _evaluate_rules_for_scheme(
    scheme: GovernmentScheme, inputs: Dict[str, Any]
) -> Dict[str, Any]:
    """Deterministic rule engine serving as the source of truth for scheme eligibility."""
    rules = scheme.eligibility_rules or {}
    matched: List[str] = []
    missing: List[str] = []
    ineligible_reasons: List[str] = []

    if scheme.status == "closed":
        return {
            "eligibility_status": "likely_not_eligible",
            "matched": [],
            "missing": ["Scheme is currently marked closed."],
            "explanation": f"{scheme.scheme_name} is currently closed for applications. Check {scheme.official_url} for future announcements.",
        }

    # 1. State check
    state_req = rules.get("state_required")
    farmer_state = (inputs.get("state") or "").strip()
    if state_req:
        if not farmer_state:
            missing.append(f"State residency ({state_req} required)")
        elif farmer_state.lower() != str(state_req).lower():
            ineligible_reasons.append(f"Scheme is restricted to {state_req} farmers (your state: {farmer_state}).")
        else:
            matched.append(f"Farmer state matches {state_req}.")

    # 2. Landholding & ownership check
    ownership = (inputs.get("ownership_status") or "").strip().lower()
    allowed_tenancy = [t.lower() for t in rules.get("allowed_tenancy", [])]
    if rules.get("requires_land_ownership"):
        if not ownership:
            missing.append("Land ownership / tenancy status (required to verify land title eligibility)")
        elif ownership != "owner":
            ineligible_reasons.append(
                f"Scheme requires land ownership in the farmer's name (provided: {ownership})."
            )
        else:
            matched.append("Land ownership status satisfies title requirement.")
    elif allowed_tenancy:
        if not ownership:
            missing.append("Land ownership / tenancy status")
        elif ownership in allowed_tenancy:
            matched.append(f"Cultivation status ({ownership}) is covered.")
        else:
            ineligible_reasons.append(f"Cultivation status '{ownership}' is not covered under documented rules.")

    # 3. Landholding category check
    land_cat = (inputs.get("landholding_category") or "").strip().lower()
    allowed_land = [c.lower() for c in rules.get("allowed_landholding_categories", [])]
    if allowed_land:
        if not land_cat:
            missing.append("Landholding size / category")
        elif land_cat in allowed_land:
            matched.append(f"Landholding category ({land_cat.replace('_', ' ')}) is eligible.")
        else:
            ineligible_reasons.append(f"Landholding category ({land_cat}) falls outside scheme target limits.")

    # 4. Water source / irrigation check
    if rules.get("requires_water_source"):
        irr_avail = inputs.get("irrigation_available")
        if irr_avail is None:
            missing.append("Irrigation / water source availability (borewell, well, canal, or pond)")
        elif irr_avail is False:
            ineligible_reasons.append(
                "Micro-irrigation assistance requires a functional farm water source (well, borewell, pond, or canal)."
            )
        else:
            matched.append("Farm has an available water source for micro-irrigation.")

    # 5. Farming category preference (e.g. Krishi Bhagya rainfed/dryland)
    pref_farming = [f.lower() for f in rules.get("preferred_farming_categories", [])]
    farmer_farming = (inputs.get("farming_category") or "").strip().lower()
    if pref_farming:
        if not farmer_farming:
            missing.append("Farming category (e.g. rainfed / dryland vs irrigated)")
        elif farmer_farming in pref_farming:
            matched.append(f"Farming category ({farmer_farming}) matches scheme focus.")
        else:
            matched.append(f"Farming category noted ({farmer_farming}); scheme prioritizes {', '.join(pref_farming)} farms.")

    # 6. Crop keyword check
    crop_keywords = [k.lower() for k in rules.get("crop_keywords", [])]
    farmer_crop = (inputs.get("crop_type") or "").strip()
    if crop_keywords:
        if not farmer_crop:
            missing.append("Primary crop cultivated (required for crop-specific scheme verification)")
        elif any(kw in farmer_crop.lower() for kw in crop_keywords):
            matched.append(f"Cultivated crop '{farmer_crop}' aligns with scheme crop scope.")
        else:
            ineligible_reasons.append(
                f"Scheme targets {', '.join(scheme.crop_categories)} rather than '{farmer_crop}'."
            )

    # 7. Required generic fields
    for req_field in rules.get("required_fields", []):
        if req_field == "district" and not inputs.get("district"):
            missing.append("Karnataka district")
        elif req_field == "taluk" and not inputs.get("taluk"):
            missing.append("Taluk")
        elif req_field == "landholding_acres" and inputs.get("landholding_acres") is None:
            missing.append("Landholding size (in acres)")

    # 8. Karnataka FRUITS ID check note for state schemes
    if scheme.scheme_type == "state" and scheme.slug != "fruits-karnataka":
        if inputs.get("has_fruits_id") is False:
            missing.append("Karnataka FRUITS ID (FID) registration required before DBT claim")
        elif inputs.get("has_fruits_id") is True:
            matched.append("Karnataka FRUITS ID confirmed.")

    if scheme.slug == "yashaswini-farmer-health" and inputs.get("is_cooperative_member") is False:
        ineligible_reasons.append("Yashaswini enrollment generally requires membership in a rural cooperative society.")
    elif scheme.slug == "yashaswini-farmer-health" and inputs.get("is_cooperative_member") is True:
        matched.append("Cooperative society membership confirmed.")

    # Determine final deterministic status
    if ineligible_reasons:
        status = "likely_not_eligible"
        explanation = " ".join(ineligible_reasons)
    elif missing:
        status = "additional_info_required"
        explanation = (
            f"Some details are still needed to confirm preliminary fit for {scheme.scheme_name}: "
            + "; ".join(missing)
            + "."
        )
    elif scheme.status == "requires_confirmation" or rules.get("note"):
        if scheme.status == "requires_confirmation":
            status = "verification_required"
            explanation = (
                f"Your inputs align with core documented rules for {scheme.scheme_name}, "
                f"but active seasonal intake / taluk allocation must be confirmed officially. "
                f"{scheme.status_note or rules.get('note', '')}"
            ).strip()
        else:
            status = "likely_eligible"
            explanation = (
                f"Based on your provided profile, you appear to meet the primary documented criteria for {scheme.scheme_name}. "
                f"{rules.get('note', '')}"
            ).strip()
    else:
        status = "likely_eligible"
        explanation = f"Your provided details match the primary documented eligibility criteria for {scheme.scheme_name}."

    return {
        "eligibility_status": status,
        "matched": list(dict.fromkeys(matched)),
        "missing": list(dict.fromkeys(missing)),
        "explanation": explanation,
    }


def _generate_ai_eligibility_explanations(
    inputs: Dict[str, Any],
    evaluations: Sequence[Tuple[GovernmentScheme, Dict[str, Any]]],
    settings: Settings,
) -> Dict[str, str]:
    """Use Gemini to craft clear farmer-friendly explanations without altering rule-based statuses."""
    if not settings.LLM_API_KEY or (settings.LLM_PROVIDER or "gemini").strip().lower() != "gemini":
        return {}

    summary_items = [
        {
            "scheme_id": str(scheme.id),
            "scheme_name": scheme.scheme_name,
            "deterministic_status": STATUS_LABELS[ev["eligibility_status"]],
            "matched_criteria": ev["matched"],
            "missing_requirements": ev["missing"],
            "rule_summary": ev["explanation"],
            "scheme_note": scheme.status_note or "",
        }
        for scheme, ev in evaluations
    ]

    system_prompt = (
        "You are AGRONEX, a careful agricultural scheme advisor for farmers in Karnataka, India.\n"
        "For each scheme provided, write a concise (2-3 sentence) preliminary explanation in plain English explaining:\n"
        "1. Why the farmer may qualify or why additional info/verification is needed or why they may not qualify.\n"
        "2. Clearly remind them that final eligibility depends on official government/RSK/portal verification.\n"
        "STRICT RULES:\n"
        "- NEVER contradict or change the provided `deterministic_status`.\n"
        "- NEVER invent subsidy amounts, deadlines, or unverified eligibility rules.\n"
        'Return valid JSON object: {"explanations": {"<scheme_id>": "<concise explanation>"}}.'
    )
    user_prompt = (
        f"FARMER INPUTS:\n{json.dumps(inputs, default=str)}\n\n"
        f"RULE-BASED EVALUATIONS:\n{json.dumps(summary_items, indent=2)}"
    )

    model = (settings.LLM_MODEL or "gemini-3.5-flash-lite").strip()
    if model.startswith("models/"):
        model = model[len("models/") :]
    url = f"{GEMINI_API_BASE}/{model}:generateContent"

    try:
        response = httpx.post(
            url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": settings.LLM_API_KEY,
            },
            json={
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {
                    "temperature": 0.2,
                    "responseMimeType": "application/json",
                },
            },
            timeout=25.0,
        )
        response.raise_for_status()
        raw_text = _extract_response_text(response.json())
        parsed = json.loads(raw_text)
        explanations = parsed.get("explanations") if isinstance(parsed, dict) else None
        if isinstance(explanations, dict):
            return {
                str(k): str(v).strip()
                for k, v in explanations.items()
                if isinstance(v, str) and v.strip()
            }
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("Gemini scheme eligibility enrichment fallback (%s)", exc.__class__.__name__)
    return {}


def check_scheme_eligibility_for_user(
    current_user: AuthenticatedUser,
    payload: SchemeEligibilityCheckRequest,
    db: Session,
    settings: Settings,
) -> SchemeEligibilityCheckResponse:
    """Evaluate farmer inputs against documented scheme rules, enrich with Gemini, and persist checks."""
    ensure_schemes_seeded(db)
    user_uuid = uuid.UUID(current_user.user_id)
    prefill = get_farmer_eligibility_prefill(user_uuid, db)

    prefilled_fields: List[str] = []
    state_val = payload.state or prefill.state or "Karnataka"
    if not payload.state and prefill.state:
        prefilled_fields.append("state")

    district_val = payload.district or prefill.district
    if not payload.district and prefill.district:
        prefilled_fields.append("district")

    taluk_val = payload.taluk or prefill.taluk
    if not payload.taluk and prefill.taluk:
        prefilled_fields.append("taluk")

    acres_val = payload.landholding_acres if payload.landholding_acres is not None else prefill.landholding_acres
    if payload.landholding_acres is None and prefill.landholding_acres is not None:
        prefilled_fields.append("landholding_acres")

    land_cat_val = (
        payload.landholding_category
        or _infer_landholding_category(acres_val)
        or prefill.landholding_category
    )
    if not payload.landholding_category and land_cat_val:
        prefilled_fields.append("landholding_category")

    crop_val = payload.crop_type or (", ".join(prefill.crop_types[:3]) if prefill.crop_types else None)
    if not payload.crop_type and prefill.crop_types:
        prefilled_fields.append("crop_type")

    irr_val = (
        payload.irrigation_available
        if payload.irrigation_available is not None
        else prefill.irrigation_available
    )
    if payload.irrigation_available is None and prefill.irrigation_available is not None:
        prefilled_fields.append("irrigation_available")

    farming_cat_val = payload.farming_category
    if not farming_cat_val and irr_val is not None:
        farming_cat_val = "irrigated" if irr_val else "rainfed"

    evaluated_inputs: Dict[str, Any] = {
        "state": state_val,
        "district": district_val,
        "taluk": taluk_val,
        "landholding_acres": acres_val,
        "landholding_category": land_cat_val,
        "ownership_status": payload.ownership_status,
        "crop_type": crop_val,
        "farming_category": farming_cat_val,
        "irrigation_available": irr_val,
        "has_fruits_id": payload.has_fruits_id,
        "is_cooperative_member": payload.is_cooperative_member,
        "additional_notes": payload.additional_notes,
    }

    if payload.scheme_id is not None:
        target = db.get(GovernmentScheme, payload.scheme_id)
        if target is None:
            raise NotFoundError("Government scheme not found")
        schemes = [target]
    else:
        schemes = list(
            db.scalars(
                select(GovernmentScheme).order_by(
                    GovernmentScheme.scheme_type.asc(), GovernmentScheme.scheme_name.asc()
                )
            ).all()
        )

    rule_pairs: List[Tuple[GovernmentScheme, Dict[str, Any]]] = [
        (scheme, _evaluate_rules_for_scheme(scheme, evaluated_inputs))
        for scheme in schemes
    ]

    ai_explanations: Dict[str, str] = {}
    if payload.use_ai_guidance:
        ai_explanations = _generate_ai_eligibility_explanations(
            inputs=evaluated_inputs,
            evaluations=rule_pairs,
            settings=settings,
        )

    results: List[SchemeEvaluationItem] = []
    saved_records: List[SchemeEligibilityCheck] = []
    for scheme, ev in rule_pairs:
        sid_str = str(scheme.id)
        ai_text = ai_explanations.get(sid_str)
        explanation_text = ai_text or ev["explanation"]
        ai_used = bool(ai_text)

        record = SchemeEligibilityCheck(
            user_id=user_uuid,
            scheme_id=scheme.id,
            eligibility_status=ev["eligibility_status"],
            farmer_inputs=evaluated_inputs,
            eligibility_explanation=explanation_text,
            matched_criteria=ev["matched"],
            missing_requirements=ev["missing"],
            ai_guidance_used=ai_used,
        )
        db.add(record)
        saved_records.append(record)

    db.commit()
    for record, (scheme, ev) in zip(saved_records, rule_pairs):
        db.refresh(record)
        results.append(
            SchemeEvaluationItem(
                check_id=record.id,
                scheme_id=scheme.id,
                scheme_name=scheme.scheme_name,
                scheme_type=scheme.scheme_type,  # type: ignore[arg-type]
                status_label=STATUS_LABELS[ev["eligibility_status"]],  # type: ignore[arg-type]
                eligibility_status=ev["eligibility_status"],  # type: ignore[arg-type]
                explanation=record.eligibility_explanation,
                matched_criteria=ev["matched"],
                missing_requirements=ev["missing"],
                required_documents=list(scheme.required_documents or []),
                official_url=scheme.official_url,
                ai_guidance_used=record.ai_guidance_used,
                disclaimer=PRELIMINARY_NOTICE,
            )
        )

    # Sort most actionable results first (likely_eligible -> verification_required -> additional_info -> not_eligible)
    order_rank = {
        "likely_eligible": 0,
        "verification_required": 1,
        "additional_info_required": 2,
        "likely_not_eligible": 3,
    }
    results.sort(key=lambda r: (order_rank.get(r.eligibility_status, 9), r.scheme_name))

    return SchemeEligibilityCheckResponse(
        evaluated_inputs=evaluated_inputs,
        prefilled_from_profile=prefilled_fields,
        results=results,
        preliminary_notice=PRELIMINARY_NOTICE,
    )


def get_my_eligibility_checks(
    current_user: AuthenticatedUser,
    db: Session,
    limit: int = 30,
) -> MyEligibilityResponse:
    """Return strictly user-owned eligibility check history and AGRONEX profile prefill."""
    ensure_schemes_seeded(db)
    user_uuid = uuid.UUID(current_user.user_id)
    prefill = get_farmer_eligibility_prefill(user_uuid, db)

    stmt = (
        select(SchemeEligibilityCheck, GovernmentScheme)
        .join(GovernmentScheme, SchemeEligibilityCheck.scheme_id == GovernmentScheme.id)
        .where(SchemeEligibilityCheck.user_id == user_uuid)
        .order_by(SchemeEligibilityCheck.created_at.desc())
        .limit(limit)
    )
    rows = db.execute(stmt).all()
    items = [
        SavedEligibilityCheckRecord(
            id=check.id,
            scheme_id=check.scheme_id,
            scheme_name=scheme.scheme_name,
            scheme_type=scheme.scheme_type,  # type: ignore[arg-type]
            official_url=scheme.official_url,
            eligibility_status=check.eligibility_status,  # type: ignore[arg-type]
            status_label=STATUS_LABELS.get(check.eligibility_status, "Eligibility Verification Required"),
            farmer_inputs=dict(check.farmer_inputs or {}),
            eligibility_explanation=check.eligibility_explanation,
            matched_criteria=list(check.matched_criteria or []),
            missing_requirements=list(check.missing_requirements or []),
            ai_guidance_used=check.ai_guidance_used,
            created_at=check.created_at,
        )
        for check, scheme in rows
    ]
    return MyEligibilityResponse(items=items, total=len(items), profile_prefill=prefill)


def get_rsk_guidance(
    district: Optional[str] = None,
    taluk: Optional[str] = None,
) -> RskGuidanceResponse:
    """Return verified Karnataka RSK departmental portals, helpline, and district/taluk directory guidance."""
    districts = sorted(KARNATAKA_TALUKS_BY_DISTRICT.keys())
    matched_district: Optional[str] = None
    if district and district.strip():
        d_clean = district.strip().lower()
        matched_district = next((d for d in districts if d.lower() == d_clean), district.strip())

    taluks = KARNATAKA_TALUKS_BY_DISTRICT.get(matched_district or "", [])
    matched_taluk = taluk.strip() if taluk and taluk.strip() else None

    return RskGuidanceResponse(
        selected_district=matched_district,
        selected_taluk=matched_taluk,
        available_districts=districts,
        taluks_for_district=taluks,
        **RSK_REFERENCE_INFO,
    )

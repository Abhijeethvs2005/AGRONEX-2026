import base64
import json
import time
from typing import Any, Dict, List, Optional

import httpx
from pydantic import ValidationError

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.core.languages import get_language_spec
from app.core.logging import get_logger
from app.rag.llm import (
    GEMINI_API_BASE,
    _TRANSIENT_STATUS_CODES,
    _extract_response_text,
    _map_gemini_http_status_error,
)
from app.schemas.crop_doctor import ImageQualityAssessment, StructuredCropDiagnosis

logger = get_logger(__name__)

VISION_TIMEOUT_SECONDS = 45.0


def _build_crop_doctor_prompts(
    farmer_crop_hint: Optional[str],
    quality: ImageQualityAssessment,
    language: str,
) -> Dict[str, str]:
    """Build visual-evidence-first plant pathology prompts for Gemini Vision."""
    lang_spec = get_language_spec(language or "en")
    lang_label = f"{lang_spec.english_name} ({lang_spec.native_name}, {lang_spec.script_name} script)"

    system_prompt = (
        "You are AGRONEX Crop Doctor, a careful, scientifically honest agricultural plant pathology and "
        "entomology visual screening assistant supporting farmers in Karnataka and across India.\n"
        f"TARGET RESPONSE LANGUAGE: {lang_label} [code={lang_spec.code}].\n"
        f"Write all human-readable string values (identified_crop, primary_condition, visible_symptoms, "
        f"diagnostic_reasoning, possible_causes, alternative_possibilities, prevention_methods, "
        f"management_recommendations, additional_info_needed, expert_consultation_note) in {lang_label}.\n\n"
        "STRICT VISUAL EVIDENCE & SAFETY RULES:\n"
        "1. Inspect the ACTUAL uploaded image carefully before concluding anything. NEVER guess from filename or text alone.\n"
        "2. FIRST evaluate image suitability: Is an actual plant, leaf, stem, or fruit clearly visible (`is_plant_visible`)? "
        "Is focus, lighting, and distance adequate (`visual_quality`)?\n"
        "   - If NO plant is visible (e.g., blank frame, soil only, random object, solid color, screenshot, indoor scene), "
        "set `is_plant_visible=false`, `condition_category='non_plant'`, `evidence_strength='insufficient'`, `is_uncertain=true`, "
        "`primary_condition='No plant or crop leaf detected in image'`, and explain what crop photo is needed.\n"
        "   - If the photo is too blurry, dark, overexposed, distant, or obstructed to inspect leaf spots/surfaces reliably, "
        "set `is_uncertain=true`, `condition_category='uncertain'`, `evidence_strength='insufficient'` or `'low'`, "
        "state `primary_condition='Uncertain — Image Too Unclear for Reliable Screening'`, and list concrete retake steps in `additional_info_needed`.\n"
        "3. SECOND identify the crop VISUALLY from leaf shape, venation, margins, compound leaflets, or stem/fruit morphology (`identified_crop`). "
        "If farmer_crop_hint was provided, verify whether the image actually matches it (`crop_matches_selection`); do NOT blindly repeat a wrong crop hint.\n"
        "4. THIRD list ONLY directly observed visual symptoms in `visible_symptoms` (e.g., concentric dark brown rings with yellow halo, "
        "white powdery patches on upper surface, interveinal chlorosis, chewed leaf margins, leaf-miner tunnels, marginal scorching). "
        "Never claim symptoms that are not visibly present.\n"
        "5. FOURTH classify `condition_category` strictly among: "
        "'healthy', 'disease', 'pest_damage', 'nutrient_deficiency', 'environmental_stress', 'uncertain', 'non_plant'.\n"
        "   - Do NOT confuse abiotic nutrient deficiencies (uniform yellowing, interveinal chlorosis, tip burn) or insect feeding/mites "
        "with infectious fungal/bacterial/viral diseases.\n"
        "   - If healthy foliage with no visible lesions/deficiency/pest signs is clearly shown, choose 'healthy'.\n"
        "   - If visual evidence is ambiguous or overlapping, set `is_uncertain=true`, keep `evidence_strength='low'` or `'moderate'`, "
        "and include plausible differential candidates in `alternative_possibilities`.\n"
        "6. NEVER invent numerical confidence percentages. Only set `evidence_strength` ('high', 'moderate', 'low', or 'insufficient').\n"
        "7. NEVER prescribe exact chemical pesticide, fungicide, or bactericide dosage rates (such as exact ml/L or g/L) without official "
        "label and local expert confirmation. Provide crop-specific sanitation, cultural practices, resistant varieties, IPM scouting, "
        "and recommend consulting local Karnataka KVK / Raitha Samparka Kendra (RSK) / registered label guidance before chemical sprays.\n"
        "8. Respond strictly with valid JSON matching this schema:\n"
        "{\n"
        '  "is_plant_visible": boolean,\n'
        '  "visual_quality": "clear" | "slightly_unclear" | "blurry" | "too_dark" | "overexposed" | "too_distant" | "obstructed" | "blank",\n'
        '  "identified_crop": string,\n'
        '  "crop_matches_selection": boolean | null,\n'
        '  "condition_category": "healthy" | "disease" | "pest_damage" | "nutrient_deficiency" | "environmental_stress" | "uncertain" | "non_plant",\n'
        '  "primary_condition": string,\n'
        '  "evidence_strength": "high" | "moderate" | "low" | "insufficient",\n'
        '  "is_uncertain": boolean,\n'
        '  "visible_symptoms": [string],\n'
        '  "diagnostic_reasoning": string,\n'
        '  "possible_causes": [string],\n'
        '  "alternative_possibilities": [string],\n'
        '  "prevention_methods": [string],\n'
        '  "management_recommendations": [string],\n'
        '  "additional_info_needed": [string],\n'
        '  "expert_consultation_note": string\n'
        "}"
    )

    hint_text = (
        f"Farmer-selected crop hint: '{farmer_crop_hint}'. Verify visually whether the leaf matches this crop before diagnosing."
        if farmer_crop_hint
        else "No crop name hint provided; identify the crop species directly from the image if possible."
    )

    user_prompt = (
        f"{hint_text}\n"
        f"Automated pixel quality telemetry: status={quality.quality_status}, "
        f"issues={quality.issues or ['none']}, metrics={json.dumps(quality.metrics)}.\n"
        "Analyze the attached image carefully and return the structured JSON visual health screening."
    )

    return {"system_prompt": system_prompt, "user_prompt": user_prompt}


def _normalize_vision_payload(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Coerce optional/missing lists and normalize string values safely before Pydantic validation."""
    list_fields = (
        "visible_symptoms",
        "possible_causes",
        "alternative_possibilities",
        "prevention_methods",
        "management_recommendations",
        "additional_info_needed",
    )
    cleaned = dict(raw)
    for field in list_fields:
        val = cleaned.get(field)
        if val is None:
            cleaned[field] = []
        elif isinstance(val, str):
            cleaned[field] = [val.strip()] if val.strip() else []
        elif isinstance(val, list):
            cleaned[field] = [str(item).strip() for item in val if str(item).strip()]
        else:
            cleaned[field] = []

    if not str(cleaned.get("identified_crop") or "").strip():
        cleaned["identified_crop"] = "Unknown / Unidentified"
    if not str(cleaned.get("primary_condition") or "").strip():
        cleaned["primary_condition"] = "Uncertain — Unable to Determine Condition"

    # Keep conservative certainty flags consistent
    category = str(cleaned.get("condition_category") or "uncertain").strip().lower()
    if category in {"uncertain", "non_plant"}:
        cleaned["is_uncertain"] = True
    if not cleaned.get("is_plant_visible", True):
        cleaned["condition_category"] = "non_plant"
        cleaned["is_uncertain"] = True
        cleaned["evidence_strength"] = "insufficient"

    cleaned["is_ai_generated_screening"] = True
    return cleaned


def analyze_leaf_with_gemini_vision(
    image_bytes: bytes,
    farmer_crop_hint: Optional[str],
    quality: ImageQualityAssessment,
    language: str,
    settings: Settings,
) -> Dict[str, Any]:
    """Send preprocessed leaf JPEG bytes to Google Gemini Vision and parse structured diagnosis."""
    if not settings.LLM_API_KEY:
        raise ServiceUnavailableError(
            message="Gemini Vision API key (LLM_API_KEY) is not configured.",
            code="ai_not_configured",
        )

    provider = (settings.LLM_PROVIDER or "gemini").strip().lower()
    if provider != "gemini":
        raise ServiceUnavailableError(
            message=f"Configured LLM provider '{settings.LLM_PROVIDER}' does not support Gemini Vision.",
            code="ai_unsupported_provider",
        )

    model = (settings.LLM_MODEL or "gemini-3.5-flash-lite").strip()
    if model.startswith("models/"):
        model = model[len("models/") :]

    url = f"{GEMINI_API_BASE}/{model}:generateContent"
    prompts = _build_crop_doctor_prompts(farmer_crop_hint, quality, language)
    encoded_image = base64.b64encode(image_bytes).decode("ascii")

    request_body = {
        "systemInstruction": {"parts": [{"text": prompts["system_prompt"]}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompts["user_prompt"]},
                    {
                        "inlineData": {
                            "mimeType": "image/jpeg",
                            "data": encoded_image,
                        }
                    },
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }
    request_headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": settings.LLM_API_KEY,
    }

    try:
        response: Optional[httpx.Response] = None
        for attempt in range(2):
            response = httpx.post(
                url,
                headers=request_headers,
                json=request_body,
                timeout=VISION_TIMEOUT_SECONDS,
            )
            if response.status_code in _TRANSIENT_STATUS_CODES and attempt == 0:
                logger.warning(
                    "Gemini Vision transient HTTP %s (model=%s); retrying once",
                    response.status_code,
                    model,
                )
                time.sleep(0.8)
                continue
            break

        assert response is not None
        response.raise_for_status()
        raw_text = _extract_response_text(response.json())
        parsed = json.loads(raw_text)
        if not isinstance(parsed, dict):
            raise ValueError("Gemini Vision response JSON must be an object")
        diagnosis = StructuredCropDiagnosis(**_normalize_vision_payload(parsed))
        return {
            "model_version": model,
            "diagnosis": diagnosis,
        }
    except httpx.HTTPStatusError as exc:
        raise _map_gemini_http_status_error(exc, model=model) from exc
    except httpx.TimeoutException as exc:
        logger.warning("Gemini Vision timed out after %ss (model=%s)", VISION_TIMEOUT_SECONDS, model)
        raise ServiceUnavailableError(
            message="AI Crop Doctor timed out waiting for Gemini Vision analysis. Please retry.",
            code="ai_timeout",
        ) from exc
    except httpx.HTTPError as exc:
        logger.warning("Gemini Vision network error: %s", exc.__class__.__name__)
        raise ServiceUnavailableError(
            message="AI Crop Doctor could not reach Google Gemini Vision service. Check connectivity and try again.",
            code="ai_provider_unavailable",
        ) from exc
    except (ValueError, KeyError, IndexError, TypeError, ValidationError) as exc:
        logger.warning("Gemini Vision response parsing failed: %s", exc.__class__.__name__)
        raise ServiceUnavailableError(
            message="AI Crop Doctor received an incomplete or malformed diagnosis from Gemini Vision.",
            code="ai_invalid_response",
        ) from exc

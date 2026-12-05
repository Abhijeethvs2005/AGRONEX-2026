import hashlib
import io
import json
import pickle
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
import numpy as np
from fastapi import UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.crop_doctor_catalog import (
    DATASET_COVERED_CROPS,
    DATASET_METADATA,
    DIAGNOSIS_DISCLAIMER,
    UNSUPPORTED_KARNATAKA_CROPS,
    get_educational_scouting_guidance,
    is_crop_supported_by_datasets,
)
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.core.security import AuthenticatedUser
from app.models.crop import Crop
from app.models.crop_health import CropHealthRecord
from app.models.farm import Farm
from app.repositories.base import UserOwnedRepository
from app.schemas.crop_doctor import (
    CropDoctorAnalysisResponse,
    CropDoctorModelInfoResponse,
    CropHealthRecordSummary,
    DatasetAttributionItem,
    DiseasePredictionCandidate,
    ImageQualityAssessment,
    PreprocessedImageSummary,
    StructuredCropDiagnosis,
)
from app.services.crop_doctor_vision import analyze_leaf_with_gemini_vision

logger = get_logger(__name__)

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MIN_IMAGE_DIMENSION = 32
LOW_RES_WARNING_DIMENSION = 160
VISION_MAX_DIMENSION = 1280
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
DEFAULT_ARTIFACT_DIR = Path(__file__).resolve().parents[2] / "ml" / "artifacts"


def _is_gemini_vision_configured(settings: Settings) -> bool:
    return bool(
        settings.LLM_API_KEY
        and (settings.LLM_PROVIDER or "gemini").strip().lower() == "gemini"
    )


def _load_evaluated_model_state(artifact_dir: Optional[Path] = None) -> Dict[str, Any]:
    target_dir = artifact_dir or DEFAULT_ARTIFACT_DIR
    model_path = target_dir / "crop_doctor_model.pkl"
    report_path = target_dir / "evaluation_report.json"

    if not model_path.exists() or not report_path.exists():
        return {"trained": False, "model_version": None, "evaluation": None, "bundle": None}

    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        with model_path.open("rb") as f:
            bundle = pickle.load(f)
        if not report.get("model_trained"):
            return {"trained": False, "model_version": None, "evaluation": None, "bundle": None}
        return {
            "trained": True,
            "model_version": report.get("model_version"),
            "evaluation": report,
            "bundle": bundle,
        }
    except Exception as exc:
        logger.warning("Failed loading crop doctor model artifact: %s", exc.__class__.__name__)
        return {"trained": False, "model_version": None, "evaluation": None, "bundle": None}


def get_crop_doctor_model_info(
    settings: Settings,
    artifact_dir: Optional[Path] = None,
) -> CropDoctorModelInfoResponse:
    """Report honest model training/evaluation state, Vision AI status, and dataset limitations."""
    state = _load_evaluated_model_state(artifact_dir)
    endpoint_configured = bool(settings.DISEASE_MODEL_ENDPOINT)
    vision_configured = _is_gemini_vision_configured(settings)
    local_trained = bool(state["trained"])
    model_trained = bool(local_trained or endpoint_configured)

    model_version = state["model_version"]
    if local_trained:
        engine = "local-classifier"
        msg = f"Trained and evaluated local model loaded ({state['model_version']})."
    elif endpoint_configured:
        engine = "external-endpoint"
        msg = "External disease classification inference endpoint is configured."
    elif vision_configured:
        model_version = (settings.LLM_MODEL or "gemini-3.5-flash-lite").strip()
        engine = f"gemini-vision ({model_version})"
        msg = (
            f"Google Gemini Multimodal Vision ({model_version}) is active for visual crop, leaf symptom, "
            "pest, and nutrient deficiency screening across crops. No local PlantVillage/PlantDoc "
            "classifier artifact is loaded; visual AI outputs are screening aids and never lab-confirmed diagnoses."
        )
    else:
        engine = "unconfigured"
        msg = (
            "No trained PlantVillage/PlantDoc disease classification model artifact or Gemini Vision API key "
            "is configured yet. Image upload validation and preprocessing are active, and predictions remain "
            "disabled until a vision provider or trained model is configured."
        )

    return CropDoctorModelInfoResponse(
        model_trained=model_trained,
        model_version=model_version,
        analysis_engine=engine,
        vision_ai_configured=vision_configured,
        local_model_trained=local_trained,
        evaluation_metrics=state["evaluation"],
        status_message=msg,
        supported_dataset_crops=DATASET_COVERED_CROPS,
        unsupported_karnataka_crops=UNSUPPORTED_KARNATAKA_CROPS,
        datasets=[DatasetAttributionItem(**d) for d in DATASET_METADATA],
        diagnosis_disclaimer=DIAGNOSIS_DISCLAIMER,
    )


def assess_image_quality(clean_rgb: Image.Image) -> ImageQualityAssessment:
    """Compute objective pixel-level lighting, contrast, resolution, and blur metrics."""
    orig_w, orig_h = clean_rgb.size
    probe = clean_rgb.copy()
    probe.thumbnail((512, 512), Image.Resampling.BILINEAR)
    gray = np.asarray(probe.convert("L"), dtype=np.float32)

    mean_brightness = float(gray.mean())
    contrast_std = float(gray.std())
    sharpness_score = 0.0
    if gray.shape[0] >= 3 and gray.shape[1] >= 3:
        center = gray[1:-1, 1:-1]
        lap = 4.0 * center - gray[:-2, 1:-1] - gray[2:, 1:-1] - gray[1:-1, :-2] - gray[1:-1, 2:]
        sharpness_score = float(np.var(lap))

    issues: List[str] = []
    quality_status = "good"

    if min(orig_w, orig_h) < LOW_RES_WARNING_DIMENSION:
        issues.append(
            f"Low image resolution ({orig_w}x{orig_h}px). Capture a closer photo (ideally >= 300px) to see fine leaf spots clearly."
        )
        quality_status = "marginal"

    if contrast_std < 6.0:
        issues.append("Image appears blank or uniform with no visible leaf texture or symptom details.")
        quality_status = "poor"
    elif mean_brightness < 24.0:
        issues.append("Image is severely underexposed/dark. Retake the photo in bright, indirect daylight.")
        quality_status = "poor"
    elif mean_brightness > 238.0 and contrast_std < 22.0:
        issues.append("Image is severely overexposed or washed out by harsh glare.")
        quality_status = "poor"
    else:
        if mean_brightness < 50.0:
            issues.append("Lighting is somewhat dim; brighter daylight makes lesions easier to distinguish.")
            quality_status = "marginal"
        elif mean_brightness > 228.0:
            issues.append("Image highlights are very bright; avoid direct harsh glare on the leaf surface.")
            quality_status = "marginal"

        if sharpness_score < 4.0:
            issues.append("Image appears noticeably blurry or out of focus.")
            quality_status = "marginal" if min(orig_w, orig_h) >= LOW_RES_WARNING_DIMENSION else "poor"

    return ImageQualityAssessment(
        quality_status=quality_status,
        issues=issues,
        retry_recommended=(quality_status == "poor"),
        metrics={
            "width": int(orig_w),
            "height": int(orig_h),
            "mean_brightness": round(mean_brightness, 2),
            "contrast_std": round(contrast_std, 2),
            "sharpness_score": round(sharpness_score, 2),
        },
    )


def validate_and_preprocess_image(raw_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Validate format, size, and dimensions; produce aspect-preserved Vision JPEG and 224x224 ML JPEG."""
    if not raw_bytes:
        raise AppError("Uploaded image file is empty", status_code=422, code="validation_error")
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise AppError(
            f"Image exceeds maximum allowed size of {MAX_IMAGE_BYTES // (1024 * 1024)} MB",
            status_code=422,
            code="validation_error",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as verify_img:
            detected_format = (verify_img.format or "").upper()
            verify_img.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise AppError(
            "Uploaded file is not a valid JPEG, PNG, or WEBP image",
            status_code=422,
            code="validation_error",
        ) from exc

    if detected_format not in ALLOWED_IMAGE_FORMATS:
        raise AppError(
            f"Unsupported image format '{detected_format}'. Allowed formats: JPEG, PNG, WEBP",
            status_code=422,
            code="validation_error",
        )

    with Image.open(io.BytesIO(raw_bytes)) as img:
        orig_w, orig_h = img.size
        if min(orig_w, orig_h) < MIN_IMAGE_DIMENSION:
            raise AppError(
                f"Image dimensions ({orig_w}x{orig_h}) are too small. Minimum side is {MIN_IMAGE_DIMENSION}px.",
                status_code=422,
                code="validation_error",
            )

        clean_rgb = ImageOps.exif_transpose(img).convert("RGB")
        quality = assess_image_quality(clean_rgb)

        # Preserve aspect ratio & high-frequency lesion detail for Vision AI (max 1280px longest side)
        vision_img = clean_rgb.copy()
        vision_img.thumbnail((VISION_MAX_DIMENSION, VISION_MAX_DIMENSION), Image.Resampling.LANCZOS)
        vision_buf = io.BytesIO()
        vision_img.save(vision_buf, format="JPEG", quality=92)
        vision_bytes = vision_buf.getvalue()

        # Standardized 224x224 RGB image for local/external fixed-size classifiers
        ml_img = clean_rgb.resize((224, 224), Image.Resampling.BILINEAR)
        out_buf = io.BytesIO()
        ml_img.save(out_buf, format="JPEG", quality=90)
        preprocessed_bytes = out_buf.getvalue()

    sha256 = hashlib.sha256(vision_bytes).hexdigest()
    safe_name = Path(filename or "leaf.jpg").name[:120]

    return {
        "summary": PreprocessedImageSummary(
            original_filename=safe_name,
            format=detected_format,
            original_width=orig_w,
            original_height=orig_h,
            preprocessed_size="224x224 RGB",
            file_size_bytes=len(raw_bytes),
            sha256=sha256,
        ),
        "quality": quality,
        "vision_bytes": vision_bytes,
        "preprocessed_bytes": preprocessed_bytes,
    }


def _run_inference_if_available(
    preprocessed_bytes: bytes,
    settings: Settings,
    artifact_dir: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    state = _load_evaluated_model_state(artifact_dir)
    if state["trained"] and state["bundle"] is not None:
        from ml.crop_doctor_pipeline import extract_color_histogram_from_bytes

        feats = extract_color_histogram_from_bytes(preprocessed_bytes).reshape(1, -1)
        clf = state["bundle"]["model"]
        labels = state["bundle"]["class_labels"]
        probs = clf.predict_proba(feats)[0]
        ranked = sorted(
            zip(labels, probs),
            key=lambda pair: float(pair[1]),
            reverse=True,
        )[:3]
        return {
            "model_version": state["model_version"],
            "predictions": [
                {"condition": str(lbl), "confidence": round(float(score), 4)}
                for lbl, score in ranked
            ],
        }

    if settings.DISEASE_MODEL_ENDPOINT:
        try:
            resp = httpx.post(
                settings.DISEASE_MODEL_ENDPOINT,
                files={"file": ("leaf.jpg", preprocessed_bytes, "image/jpeg")},
                timeout=15.0,
            )
            resp.raise_for_status()
            data = resp.json()
            preds = data.get("predictions", [])
            if isinstance(preds, list) and preds:
                return {
                    "model_version": data.get("model_version", "external-endpoint"),
                    "predictions": preds[:3],
                }
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("External disease model endpoint error: %s", exc.__class__.__name__)

    return None


def _build_poor_quality_diagnosis(
    quality: ImageQualityAssessment,
    crop_hint: Optional[str],
) -> StructuredCropDiagnosis:
    """Create an honest uncertain screening output when pixels are unreadable (blank/dark/glare)."""
    visual_quality = "blank"
    if quality.metrics.get("mean_brightness", 100) < 24.0:
        visual_quality = "too_dark"
    elif quality.metrics.get("mean_brightness", 100) > 238.0:
        visual_quality = "overexposed"

    return StructuredCropDiagnosis(
        is_plant_visible=False,
        visual_quality=visual_quality,
        identified_crop=crop_hint or "Unable to identify from unreadable image",
        crop_matches_selection=None,
        condition_category="uncertain",
        primary_condition="Uncertain — Image Quality Insufficient (Retake Required)",
        evidence_strength="insufficient",
        is_uncertain=True,
        is_ai_generated_screening=True,
        visible_symptoms=[],
        diagnostic_reasoning=(
            "Automated image quality inspection found insufficient visual detail to examine any plant "
            "or leaf symptoms safely: " + "; ".join(quality.issues)
        ),
        possible_causes=[],
        alternative_possibilities=[],
        prevention_methods=[],
        management_recommendations=[
            "Capture a clear photo in bright, indirect natural sunlight before seeking treatment advice."
        ],
        additional_info_needed=[
            "Hold the camera 15-25 cm from a single affected leaf so leaf spots and veins fill the frame.",
            "Avoid harsh shadow, camera shake, lens glare, or pitch-dark backgrounds.",
            "Include both the transition edge (green + discolored tissue) and underside of the leaf if pests are suspected.",
        ],
        expert_consultation_note=(
            "If field symptoms are spreading rapidly, share clear daylight photos or physical samples with "
            "your nearest Karnataka KVK / Raitha Samparka Kendra (RSK)."
        ),
    )


def _derive_db_severity(diagnosis: StructuredCropDiagnosis) -> Optional[str]:
    """Map structured diagnosis category/evidence strictly onto CropHealthRecord CHECK values."""
    if diagnosis.condition_category == "healthy":
        return "healthy"
    if diagnosis.condition_category in {"uncertain", "non_plant"} or diagnosis.is_uncertain:
        return None
    if diagnosis.evidence_strength == "high":
        return "moderate"
    return "low"


def _compose_educational_guidance(diagnosis: StructuredCropDiagnosis) -> str:
    sections: List[str] = []
    if diagnosis.prevention_methods:
        sections.append("Prevention: " + "; ".join(diagnosis.prevention_methods))
    if diagnosis.management_recommendations:
        sections.append("Management: " + "; ".join(diagnosis.management_recommendations))
    if diagnosis.additional_info_needed:
        sections.append("For better clarity: " + "; ".join(diagnosis.additional_info_needed))
    return "\n".join(sections) if sections else diagnosis.expert_consultation_note


def _deserialize_predictions_payload(
    raw_payload: Any,
) -> Tuple[List[DiseasePredictionCandidate], Optional[StructuredCropDiagnosis], Optional[ImageQualityAssessment]]:
    """Support both legacy list predictions_json and structured dict payloads safely."""
    if isinstance(raw_payload, list):
        return [DiseasePredictionCandidate(**p) for p in raw_payload], None, None
    if isinstance(raw_payload, dict):
        candidates = [
            DiseasePredictionCandidate(**p)
            for p in (raw_payload.get("candidates") or [])
            if isinstance(p, dict)
        ]
        diag = None
        if isinstance(raw_payload.get("diagnosis"), dict):
            try:
                diag = StructuredCropDiagnosis(**raw_payload["diagnosis"])
            except Exception:
                diag = None
        qual = None
        if isinstance(raw_payload.get("quality_assessment"), dict):
            try:
                qual = ImageQualityAssessment(**raw_payload["quality_assessment"])
            except Exception:
                qual = None
        return candidates, diag, qual
    return [], None, None


def analyze_crop_image(
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
    upload_file: UploadFile,
    raw_bytes: bytes,
    crop_name: str,
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    language: str = "en",
    artifact_dir: Optional[Path] = None,
) -> CropDoctorAnalysisResponse:
    """Validate, inspect image quality, run Vision AI or trained classifier, and persist record."""
    user_uuid = uuid.UUID(current_user.user_id)
    cleaned_crop = crop_name.strip()
    if len(cleaned_crop) < 2:
        raise AppError("Crop name must contain at least 2 characters", status_code=422, code="validation_error")

    if farm_id is not None:
        UserOwnedRepository(Farm, db).get_owned_or_raise(farm_id, user_uuid)
    if crop_id is not None:
        UserOwnedRepository(Crop, db).get_owned_or_raise(crop_id, user_uuid)

    prep = validate_and_preprocess_image(raw_bytes, upload_file.filename or "leaf.jpg")
    summary: PreprocessedImageSummary = prep["summary"]
    quality: ImageQualityAssessment = prep["quality"]

    is_auto_detect = cleaned_crop.lower() in {"auto", "auto-detect", "auto detect", "unknown"}
    farmer_hint = None if is_auto_detect else cleaned_crop
    dataset_supported = is_crop_supported_by_datasets(cleaned_crop)
    educational = get_educational_scouting_guidance(cleaned_crop)

    local_or_endpoint = None
    if dataset_supported:
        local_or_endpoint = _run_inference_if_available(
            prep["preprocessed_bytes"], settings=settings, artifact_dir=artifact_dir
        )

    predictions: List[DiseasePredictionCandidate] = []
    diagnosis: Optional[StructuredCropDiagnosis] = None
    predicted_condition: Optional[str] = None
    confidence_decimal: Optional[Decimal] = None
    model_version: Optional[str] = None
    analysis_engine: str = "unconfigured"
    db_severity: Optional[str] = None
    effective_supported_crop = dataset_supported

    # 1. Local trained classifier or dedicated ML endpoint (if explicitly present & crop in dataset)
    if local_or_endpoint is not None:
        status_val = "analyzed"
        model_trained = True
        model_version = local_or_endpoint["model_version"]
        analysis_engine = "local-classifier" if _load_evaluated_model_state(artifact_dir)["trained"] else "external-endpoint"
        predictions = [DiseasePredictionCandidate(**p) for p in local_or_endpoint["predictions"]]
        if predictions:
            predicted_condition = predictions[0].condition
            if predictions[0].confidence is not None:
                confidence_decimal = Decimal(str(round(predictions[0].confidence, 4)))
        limitations = (
            "Model trained on PlantVillage/PlantDoc data may exhibit domain shift under Karnataka field "
            "lighting, background clutter, or co-occurring nutrient deficiencies."
        )
        stored_predictions: Any = [p.model_dump() for p in predictions]

    # 2. Live Google Gemini Multimodal Vision screening (visual symptoms, any crop + auto-detect)
    elif _is_gemini_vision_configured(settings):
        status_val = "analyzed"
        model_trained = True
        effective_supported_crop = True
        configured_model = (settings.LLM_MODEL or "gemini-3.5-flash-lite").strip()

        if quality.quality_status == "poor":
            diagnosis = _build_poor_quality_diagnosis(quality, farmer_hint)
            model_version = "quality-gate"
            analysis_engine = "image-quality-gate"
        else:
            vision_out = analyze_leaf_with_gemini_vision(
                image_bytes=prep["vision_bytes"],
                farmer_crop_hint=farmer_hint,
                quality=quality,
                language=language or "en",
                settings=settings,
            )
            diagnosis = vision_out["diagnosis"]
            model_version = vision_out["model_version"]
            analysis_engine = f"gemini-vision ({model_version})"

            if (
                diagnosis.is_uncertain
                or not diagnosis.is_plant_visible
                or diagnosis.visual_quality in {"blurry", "too_dark", "overexposed", "too_distant", "obstructed", "blank"}
            ):
                quality.retry_recommended = True
                if diagnosis.visual_quality in {"blurry", "too_dark", "overexposed", "too_distant", "obstructed", "blank"}:
                    quality.quality_status = "marginal" if quality.quality_status == "good" else quality.quality_status

        predicted_condition = diagnosis.primary_condition
        db_severity = _derive_db_severity(diagnosis)
        educational = _compose_educational_guidance(diagnosis)
        limitations = (
            "AI-generated visual symptom screening only (Google Gemini Vision); NOT a laboratory-confirmed "
            "plant pathology diagnosis. Confirm serious infections and pesticide decisions with your local "
            "Karnataka KVK / Raitha Samparka Kendra (RSK) agronomist."
        )
        if diagnosis.is_uncertain:
            limitations = (
                "Visual screening marked UNCERTAIN due to insufficient or ambiguous image evidence. "
                + limitations
            )

        candidates_raw = [{"condition": diagnosis.primary_condition, "confidence": None}]
        for alt in diagnosis.alternative_possibilities[:2]:
            candidates_raw.append({"condition": alt, "confidence": None})
        predictions = [DiseasePredictionCandidate(**c) for c in candidates_raw]
        stored_predictions = {
            "candidates": candidates_raw,
            "diagnosis": diagnosis.model_dump(),
            "quality_assessment": quality.model_dump(),
            "analysis_engine": analysis_engine,
        }

    # 3. Unconfigured / Offline fallback (no API key and no local trained artifact)
    elif not dataset_supported:
        status_val = "unsupported_crop"
        model_trained = False
        limitations = (
            f"'{cleaned_crop}' is NOT covered by PlantVillage or PlantDoc open datasets, and no Vision AI "
            "provider is configured. Running a model trained on other species would produce unreliable results. "
            "Please share clear field photos with your local Karnataka KVK / RSK plant pathologist."
        )
        stored_predictions = None
    else:
        status_val = "model_not_trained"
        model_trained = False
        limitations = (
            f"'{cleaned_crop}' is in the PlantVillage/PlantDoc crop list, but no trained classification "
            "model or Gemini Vision API key is deployed yet. AGRONEX never fabricates disease predictions."
        )
        stored_predictions = None

    display_crop_name = diagnosis.identified_crop if (diagnosis and is_auto_detect) else cleaned_crop
    storage_ref = f"preprocessed/{user_uuid}/{summary.sha256[:16]}.jpg"
    record = CropHealthRecord(
        user_id=user_uuid,
        farm_id=farm_id,
        crop_id=crop_id,
        crop_name=display_crop_name,
        original_filename=summary.original_filename,
        image_storage_path=storage_ref,
        image_sha256=summary.sha256,
        supported_crop=effective_supported_crop,
        predicted_condition=predicted_condition,
        confidence_score=confidence_decimal,
        severity=db_severity,
        advisory_summary=educational,
        limitations_note=limitations,
        predictions_json=stored_predictions,
        model_version=model_version,
        status=status_val,
    )
    created = UserOwnedRepository(CropHealthRecord, db).create(record)

    return CropDoctorAnalysisResponse(
        record_id=created.id,
        crop_name=created.crop_name,
        supported_crop=effective_supported_crop,
        model_trained=model_trained,
        analysis_engine=analysis_engine,
        status=status_val,
        image_summary=summary,
        quality_assessment=quality,
        predicted_condition=predicted_condition,
        confidence_score=confidence_decimal,
        predictions=predictions,
        diagnosis=diagnosis,
        educational_guidance=educational,
        limitations_note=limitations,
        expert_consultation_recommended=True,
        diagnosis_disclaimer=DIAGNOSIS_DISCLAIMER,
        created_at=created.created_at,
    )


def list_crop_health_records_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    offset: int = 0,
    limit: int = 30,
) -> List[CropHealthRecordSummary]:
    """List crop health scans strictly owned by the authenticated farmer."""
    user_uuid = uuid.UUID(current_user.user_id)
    stmt = (
        select(CropHealthRecord)
        .where(CropHealthRecord.user_id == user_uuid)
        .order_by(CropHealthRecord.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    rows = list(db.scalars(stmt).all())
    items: List[CropHealthRecordSummary] = []
    for r in rows:
        candidates, diag, qual = _deserialize_predictions_payload(r.predictions_json)
        items.append(
            CropHealthRecordSummary(
                id=r.id,
                farm_id=r.farm_id,
                crop_id=r.crop_id,
                crop_name=r.crop_name,
                original_filename=r.original_filename,
                supported_crop=r.supported_crop,
                predicted_condition=r.predicted_condition,
                confidence_score=r.confidence_score,
                advisory_summary=r.advisory_summary,
                limitations_note=r.limitations_note,
                predictions=candidates,
                diagnosis=diag,
                quality_assessment=qual,
                model_version=r.model_version,
                status=r.status,
                created_at=r.created_at,
            )
        )
    return items


def delete_crop_health_record_for_user(
    record_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    """Delete a crop health scan record after verifying ownership."""
    UserOwnedRepository(CropHealthRecord, db).delete_for_user(
        record_id, uuid.UUID(current_user.user_id)
    )

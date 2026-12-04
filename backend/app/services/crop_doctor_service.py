import hashlib
import io
import json
import pickle
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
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
    PreprocessedImageSummary,
)

logger = get_logger(__name__)

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
DEFAULT_ARTIFACT_DIR = Path(__file__).resolve().parents[2] / "ml" / "artifacts"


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
    """Report honest model training/evaluation state and dataset licenses/limitations."""
    state = _load_evaluated_model_state(artifact_dir)
    endpoint_configured = bool(settings.DISEASE_MODEL_ENDPOINT)
    model_trained = bool(state["trained"] or endpoint_configured)

    if state["trained"]:
        msg = f"Trained and evaluated local model loaded ({state['model_version']})."
    elif endpoint_configured:
        msg = "External disease classification inference endpoint is configured."
    else:
        msg = (
            "No trained PlantVillage/PlantDoc disease classification model artifact is loaded yet. "
            "Image upload validation and preprocessing are active, and predictions will remain disabled "
            "until training and test-set evaluation are completed."
        )

    return CropDoctorModelInfoResponse(
        model_trained=model_trained,
        model_version=state["model_version"],
        evaluation_metrics=state["evaluation"],
        status_message=msg,
        supported_dataset_crops=DATASET_COVERED_CROPS,
        unsupported_karnataka_crops=UNSUPPORTED_KARNATAKA_CROPS,
        datasets=[DatasetAttributionItem(**d) for d in DATASET_METADATA],
        diagnosis_disclaimer=DIAGNOSIS_DISCLAIMER,
    )


def validate_and_preprocess_image(raw_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Validate real image format, size, and preprocess to 224x224 RGB without EXIF metadata."""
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
        clean_rgb = ImageOps.exif_transpose(img).convert("RGB").resize((224, 224))
        out_buf = io.BytesIO()
        clean_rgb.save(out_buf, format="JPEG", quality=90)
        preprocessed_bytes = out_buf.getvalue()

    sha256 = hashlib.sha256(preprocessed_bytes).hexdigest()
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
        "preprocessed_bytes": preprocessed_bytes,
    }


def _run_inference_if_available(
    preprocessed_bytes: bytes,
    settings: Settings,
    artifact_dir: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    state = _load_evaluated_model_state(artifact_dir)
    if state["trained"] and state["bundle"] is not None:
        from ml.crop_doctor_pipeline import extract_color_histogram_features
        import tempfile

        with tempfile.NamedTemporaryFile(suffix=".jpg") as tmp:
            tmp.write(preprocessed_bytes)
            tmp.flush()
            feats = extract_color_histogram_features(Path(tmp.name)).reshape(1, -1)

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


def analyze_crop_image(
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
    upload_file: UploadFile,
    raw_bytes: bytes,
    crop_name: str,
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    artifact_dir: Optional[Path] = None,
) -> CropDoctorAnalysisResponse:
    """Validate, preprocess, check dataset coverage, optionally run trained model, and persist record."""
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
    supported_crop = is_crop_supported_by_datasets(cleaned_crop)
    educational = get_educational_scouting_guidance(cleaned_crop)

    inference = None
    if supported_crop:
        inference = _run_inference_if_available(
            prep["preprocessed_bytes"], settings=settings, artifact_dir=artifact_dir
        )

    predictions: List[DiseasePredictionCandidate] = []
    predicted_condition: Optional[str] = None
    confidence_decimal: Optional[Decimal] = None
    model_version: Optional[str] = None

    if not supported_crop:
        status_val = "unsupported_crop"
        limitations = (
            f"'{cleaned_crop}' is NOT covered by PlantVillage or PlantDoc open datasets. "
            "Running a model trained on other species would produce unreliable results. "
            "Please share clear field photos with your local Karnataka KVK / RSK plant pathologist."
        )
        model_trained = bool(_load_evaluated_model_state(artifact_dir)["trained"] or settings.DISEASE_MODEL_ENDPOINT)
    elif inference is None:
        status_val = "model_not_trained"
        limitations = (
            f"'{cleaned_crop}' is in the PlantVillage/PlantDoc crop list, but no trained and evaluated "
            "classification model is deployed yet. AGRONEX never fabricates disease predictions."
        )
        model_trained = False
    else:
        status_val = "analyzed"
        model_trained = True
        model_version = inference["model_version"]
        predictions = [DiseasePredictionCandidate(**p) for p in inference["predictions"]]
        if predictions:
            predicted_condition = predictions[0].condition
            confidence_decimal = Decimal(str(round(predictions[0].confidence, 4)))
        limitations = (
            "Model trained on PlantVillage/PlantDoc data may exhibit domain shift under Karnataka field "
            "lighting, background clutter, or co-occurring nutrient deficiencies."
        )

    storage_ref = f"preprocessed/{user_uuid}/{summary.sha256[:16]}.jpg"
    record = CropHealthRecord(
        user_id=user_uuid,
        farm_id=farm_id,
        crop_id=crop_id,
        crop_name=cleaned_crop,
        original_filename=summary.original_filename,
        image_storage_path=storage_ref,
        image_sha256=summary.sha256,
        supported_crop=supported_crop,
        predicted_condition=predicted_condition,
        confidence_score=confidence_decimal,
        advisory_summary=educational,
        limitations_note=limitations,
        predictions_json=[p.model_dump() for p in predictions] if predictions else None,
        model_version=model_version,
        status=status_val,
    )
    created = UserOwnedRepository(CropHealthRecord, db).create(record)

    return CropDoctorAnalysisResponse(
        record_id=created.id,
        crop_name=created.crop_name,
        supported_crop=supported_crop,
        model_trained=model_trained,
        status=status_val,
        image_summary=summary,
        predicted_condition=predicted_condition,
        confidence_score=confidence_decimal,
        predictions=predictions,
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
    return [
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
            predictions=[DiseasePredictionCandidate(**p) for p in (r.predictions_json or [])],
            model_version=r.model_version,
            status=r.status,
            created_at=r.created_at,
        )
        for r in rows
    ]


def delete_crop_health_record_for_user(
    record_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    """Delete a crop health scan record after verifying ownership."""
    UserOwnedRepository(CropHealthRecord, db).delete_for_user(
        record_id, uuid.UUID(current_user.user_id)
    )

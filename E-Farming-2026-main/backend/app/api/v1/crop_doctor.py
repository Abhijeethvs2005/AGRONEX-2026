from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.languages import LanguageCode
from app.core.rate_limit import rate_limit
from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.crop_doctor import (
    CropDoctorAnalysisResponse,
    CropDoctorModelInfoResponse,
    CropHealthRecordListResponse,
)
from app.services.crop_doctor_service import (
    analyze_crop_image,
    delete_crop_health_record_for_user,
    get_crop_doctor_model_info,
    list_crop_health_records_for_user,
)
from app.services.localization_service import localize_texts

router = APIRouter(prefix="/crop-doctor", tags=["crop-doctor"])


@router.get(
    "/model-info",
    response_model=CropDoctorModelInfoResponse,
    summary="Get AI Crop Doctor Model Status, Dataset Licenses & Limitations",
)
def read_crop_doctor_model_info(
    settings: Settings = Depends(get_settings),
) -> CropDoctorModelInfoResponse:
    """Return honest training status, PlantVillage/PlantDoc licenses, and unsupported crop notices."""
    return get_crop_doctor_model_info(settings=settings)


@router.post(
    "/analyze",
    response_model=CropDoctorAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("crop_doctor_analyze", max_requests=20, window_seconds=60))],
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Upload & Analyze Crop Leaf Image",
)
async def upload_and_analyze_crop_image(
    crop_name: str = Form(default="Auto-detect", min_length=2, max_length=100),
    farm_id: Optional[UUID] = Form(default=None),
    crop_id: Optional[UUID] = Form(default=None),
    language: Optional[LanguageCode] = Form(default=None),
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CropDoctorAnalysisResponse:
    """Securely validate and preprocess a leaf image and run Vision AI or trained classification."""
    # Bound upload read at 5 MB + 1 byte to prevent unbounded memory allocation before validation
    raw_bytes = await file.read(5 * 1024 * 1024 + 1)
    target_lang = language or "en"
    result = await run_in_threadpool(
        analyze_crop_image,
        current_user=current_user,
        db=db,
        settings=settings,
        upload_file=file,
        raw_bytes=raw_bytes,
        crop_name=crop_name,
        farm_id=farm_id,
        crop_id=crop_id,
        language=target_lang,
    )
    if language and language != "en":
        # Structured Gemini Vision output is already generated in `target_lang`.
        if result.diagnosis is not None:
            localized = await run_in_threadpool(
                localize_texts,
                [result.limitations_note, result.diagnosis_disclaimer],
                language,
                settings,
            )
            result.limitations_note = localized[0]
            result.diagnosis_disclaimer = localized[1]
        else:
            localized = await run_in_threadpool(
                localize_texts,
                [result.educational_guidance, result.limitations_note, result.diagnosis_disclaimer],
                language,
                settings,
            )
            result.educational_guidance = localized[0]
            result.limitations_note = localized[1]
            result.diagnosis_disclaimer = localized[2]
    return result


@router.get(
    "/records",
    response_model=CropHealthRecordListResponse,
    responses={401: {"model": ErrorResponse}},
    summary="List Authenticated Farmer's Crop Doctor Scans",
)
def list_crop_doctor_records(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CropHealthRecordListResponse:
    """Return crop health scan history owned by the authenticated farmer."""
    items = list_crop_health_records_for_user(
        current_user=current_user,
        db=db,
        offset=offset,
        limit=limit,
    )
    return CropHealthRecordListResponse(items=items, total=len(items))


@router.delete(
    "/records/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Delete Crop Health Scan Record",
)
def delete_crop_doctor_record(
    record_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a crop health scan record after verifying farmer ownership."""
    delete_crop_health_record_for_user(
        record_id=record_id,
        current_user=current_user,
        db=db,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)

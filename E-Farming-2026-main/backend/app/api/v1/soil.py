from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.languages import LanguageCode
from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.soil import (
    SoilRecordCreateRequest,
    SoilRecordListResponse,
    SoilRecordResponse,
    SoilReferenceGuideResponse,
)
from app.services.localization_service import localize_texts
from app.services.soil_service import (
    create_soil_record_for_user,
    delete_soil_record_for_user,
    get_soil_reference_guide,
    list_soil_records_for_user,
)

router = APIRouter(prefix="/soil", tags=["soil"])


@router.get(
    "/reference",
    response_model=SoilReferenceGuideResponse,
    summary="Get Official Soil Health Card Reference Ranges",
)
def read_soil_reference() -> SoilReferenceGuideResponse:
    """Return ICAR / Soil Health Card critical limits and non-dosage disclaimer."""
    return get_soil_reference_guide()


def _localize_soil_record(record: SoilRecordResponse, language: Optional[LanguageCode], settings: Settings) -> SoilRecordResponse:
    if not language or language == "en":
        return record
    texts = [interp.explanation for interp in record.interpretations] + [record.dosage_disclaimer]
    tr = localize_texts(texts, language, settings)
    for idx, interp in enumerate(record.interpretations):
        interp.explanation = tr[idx]
    record.dosage_disclaimer = tr[-1]
    return record


@router.get(
    "",
    response_model=SoilRecordListResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="List Farmer's Historical Soil Records",
)
def list_soil_records(
    farm_id: Optional[UUID] = Query(default=None),
    language: Optional[LanguageCode] = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SoilRecordListResponse:
    """List soil test records owned by the authenticated farmer."""
    items = list_soil_records_for_user(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        offset=offset,
        limit=limit,
    )
    if language and language != "en":
        items = [_localize_soil_record(item, language, settings) for item in items]
    return SoilRecordListResponse(items=items, total=len(items))


@router.post(
    "",
    response_model=SoilRecordResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Record Soil Test / Soil Health Card Result",
)
def create_soil_record(
    payload: SoilRecordCreateRequest,
    language: Optional[LanguageCode] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SoilRecordResponse:
    """Save a soil test record for a farmer-owned parcel and return SHC interpretations."""
    record = create_soil_record_for_user(current_user=current_user, payload=payload, db=db)
    return _localize_soil_record(record, language, settings)


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Delete Soil Record",
)
def delete_soil_record(
    record_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a soil record after verifying ownership."""
    delete_soil_record_for_user(record_id=record_id, current_user=current_user, db=db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

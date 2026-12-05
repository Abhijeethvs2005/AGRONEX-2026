from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.languages import LanguageCode
from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.crop import (
    ActivityStatus,
    CropActivityCreateRequest,
    CropActivityListResponse,
    CropActivityResponse,
    CropActivityUpdateRequest,
    CropCatalogResponse,
    CropCreateRequest,
    CropListResponse,
    CropResponse,
    CropSeason,
    CropStatus,
    CropUpdateRequest,
)
from app.services.crop_service import (
    create_activity_for_user,
    create_crop_for_user,
    delete_activity_for_user,
    delete_crop_for_user,
    get_crop_catalog,
    get_crop_for_user,
    list_activities_for_user,
    list_crops_for_user,
    update_activity_for_user,
    update_crop_for_user,
)
from app.services.localization_service import localize_texts

router = APIRouter(prefix="/crops", tags=["crops"])


@router.get(
    "/catalog",
    response_model=CropCatalogResponse,
    summary="Get Verified Karnataka Priority Crop Catalog",
    description="Returns ICAR/UAS verified varieties and lifecycle stages for priority crops along with explicit limitation notices.",
)
def read_crop_catalog(
    language: Optional[LanguageCode] = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> CropCatalogResponse:
    """Return verified priority crop catalog."""
    catalog = get_crop_catalog()
    if language and language != "en":
        texts = [item.notes for item in catalog.items] + [catalog.limitation_notice]
        tr = localize_texts(texts, language, settings)
        for idx, item in enumerate(catalog.items):
            item.notes = tr[idx]
        catalog.limitation_notice = tr[-1]
    return catalog


@router.get(
    "/activities",
    response_model=CropActivityListResponse,
    responses={401: {"model": ErrorResponse}},
    summary="List Crop Activities for Planner",
)
def list_crop_activities(
    crop_id: Optional[UUID] = Query(default=None),
    status_filter: Optional[ActivityStatus] = Query(default=None, alias="status"),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CropActivityListResponse:
    """List scheduled, completed, and upcoming farming activities for the authenticated farmer."""
    items = list_activities_for_user(
        current_user=current_user,
        db=db,
        crop_id=crop_id,
        status_filter=status_filter,
        date_from=date_from,
        date_to=date_to,
        offset=offset,
        limit=limit,
    )
    return CropActivityListResponse(items=items, total=len(items))


@router.post(
    "/activities",
    response_model=CropActivityResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Create Crop Activity",
)
def create_crop_activity(
    payload: CropActivityCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CropActivityResponse:
    """Create a farming task linked to a farmer-owned crop."""
    return create_activity_for_user(current_user=current_user, payload=payload, db=db)


@router.put(
    "/activities/{activity_id}",
    response_model=CropActivityResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Update or Complete Crop Activity",
)
def update_crop_activity(
    activity_id: UUID,
    payload: CropActivityUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CropActivityResponse:
    """Update a crop activity after verifying ownership."""
    return update_activity_for_user(
        activity_id=activity_id,
        current_user=current_user,
        payload=payload,
        db=db,
    )


@router.delete(
    "/activities/{activity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Delete Crop Activity",
)
def delete_crop_activity(
    activity_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a crop activity after verifying ownership."""
    delete_activity_for_user(activity_id=activity_id, current_user=current_user, db=db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "",
    response_model=CropListResponse,
    responses={401: {"model": ErrorResponse}},
    summary="List Authenticated Farmer's Crops",
)
def list_crops(
    farm_id: Optional[UUID] = Query(default=None),
    season: Optional[CropSeason] = Query(default=None),
    status_filter: Optional[CropStatus] = Query(default=None, alias="status"),
    language: Optional[LanguageCode] = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CropListResponse:
    """Return active and historical crops owned by the authenticated farmer."""
    items = list_crops_for_user(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        season=season,
        status_filter=status_filter,
        offset=offset,
        limit=limit,
    )
    if language and language != "en" and items:
        notices = [item.support_advisory.limitation_notice for item in items]
        tr = localize_texts(notices, language, settings)
        for item, text in zip(items, tr):
            item.support_advisory.limitation_notice = text
    return CropListResponse(items=items, total=len(items))


@router.post(
    "",
    response_model=CropResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Add Crop to Farm",
)
def create_crop(
    payload: CropCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CropResponse:
    """Add a crop cycle to a farm owned by the authenticated farmer."""
    return create_crop_for_user(current_user=current_user, payload=payload, db=db)


@router.get(
    "/{crop_id}",
    response_model=CropResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Get Crop Details",
)
def get_crop(
    crop_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CropResponse:
    """Fetch a single crop record after verifying ownership."""
    return get_crop_for_user(crop_id=crop_id, current_user=current_user, db=db)


@router.put(
    "/{crop_id}",
    response_model=CropResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Update Crop",
)
def update_crop(
    crop_id: UUID,
    payload: CropUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CropResponse:
    """Update a crop record after verifying ownership."""
    return update_crop_for_user(crop_id=crop_id, current_user=current_user, payload=payload, db=db)


@router.delete(
    "/{crop_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Delete Crop",
)
def delete_crop(
    crop_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a crop record after verifying ownership."""
    delete_crop_for_user(crop_id=crop_id, current_user=current_user, db=db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

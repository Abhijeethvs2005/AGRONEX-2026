from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.farm import FarmCreateRequest, FarmListResponse, FarmResponse, FarmUpdateRequest
from app.services.farm_service import (
    create_farm_for_user,
    delete_farm_for_user,
    get_farm_for_user,
    list_farms_for_user,
    update_farm_for_user,
)

router = APIRouter(prefix="/farms", tags=["farms"])


@router.get(
    "",
    response_model=FarmListResponse,
    responses={401: {"model": ErrorResponse}},
    summary="List Authenticated Farmer's Farms",
)
def list_farms(
    district: Optional[str] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmListResponse:
    """Return farms owned by the authenticated farmer."""
    farms = list_farms_for_user(
        current_user=current_user,
        db=db,
        district=district,
        is_active=is_active,
        offset=offset,
        limit=limit,
    )
    items = [FarmResponse.model_validate(farm) for farm in farms]
    return FarmListResponse(items=items, total=len(items))


@router.post(
    "",
    response_model=FarmResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Create Farm Parcel",
)
def create_farm(
    payload: FarmCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmResponse:
    """Create a farm parcel associated with the authenticated user ID."""
    farm = create_farm_for_user(current_user=current_user, payload=payload, db=db)
    return FarmResponse.model_validate(farm)


@router.get(
    "/{farm_id}",
    response_model=FarmResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
    summary="Get Farm Parcel by ID",
)
def get_farm(
    farm_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmResponse:
    """Fetch a farm parcel after verifying ownership."""
    farm = get_farm_for_user(farm_id=farm_id, current_user=current_user, db=db)
    return FarmResponse.model_validate(farm)


@router.put(
    "/{farm_id}",
    response_model=FarmResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
    summary="Update Farm Parcel",
)
def update_farm(
    farm_id: UUID,
    payload: FarmUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmResponse:
    """Update a farm parcel after verifying ownership."""
    farm = update_farm_for_user(farm_id=farm_id, current_user=current_user, payload=payload, db=db)
    return FarmResponse.model_validate(farm)


@router.delete(
    "/{farm_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
    summary="Delete Farm Parcel",
)
def delete_farm(
    farm_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a farm parcel after verifying ownership."""
    delete_farm_for_user(farm_id=farm_id, current_user=current_user, db=db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

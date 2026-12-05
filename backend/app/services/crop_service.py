import uuid
from datetime import date, datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.crop_catalog import (
    GENERAL_ADVISORY_LIMITATION,
    VERIFIED_CROP_CATALOG,
    evaluate_crop_support,
)
from app.core.exceptions import AppError
from app.core.security import AuthenticatedUser
from app.models.crop import Crop, CropActivity
from app.models.farm import Farm
from app.repositories.base import UserOwnedRepository
from app.schemas.crop import (
    CropActivityCreateRequest,
    CropActivityResponse,
    CropActivityUpdateRequest,
    CropCatalogEntry,
    CropCatalogResponse,
    CropCreateRequest,
    CropResponse,
    CropSupportAdvisory,
    CropUpdateRequest,
)


def get_crop_catalog() -> CropCatalogResponse:
    """Return ICAR/UAS verified priority crop catalog and limitations."""
    entries = [CropCatalogEntry(**item) for item in VERIFIED_CROP_CATALOG]
    return CropCatalogResponse(items=entries, limitation_notice=GENERAL_ADVISORY_LIMITATION)


def serialize_crop(crop: Crop) -> CropResponse:
    """Serialize a Crop ORM instance with farm label and ICAR/UAS support notice."""
    advisory_data = evaluate_crop_support(crop.crop_name, crop.variety)
    return CropResponse(
        id=crop.id,
        user_id=crop.user_id,
        farm_id=crop.farm_id,
        farm_name=crop.farm.name if crop.farm else None,
        crop_name=crop.crop_name,
        variety=crop.variety,
        season=crop.season,
        sowing_date=crop.sowing_date,
        expected_harvest_date=crop.expected_harvest_date,
        actual_harvest_date=crop.actual_harvest_date,
        planted_area_acres=crop.planted_area_acres,
        growth_stage=crop.growth_stage,
        status=crop.status,
        expected_yield_quintals=crop.expected_yield_quintals,
        notes=crop.notes,
        support_advisory=CropSupportAdvisory(**advisory_data),
        created_at=crop.created_at,
        updated_at=crop.updated_at,
    )


def serialize_activity(activity: CropActivity) -> CropActivityResponse:
    """Serialize a CropActivity ORM instance with crop & farm context."""
    crop = activity.crop
    return CropActivityResponse(
        id=activity.id,
        user_id=activity.user_id,
        crop_id=activity.crop_id,
        crop_name=crop.crop_name if crop else None,
        farm_id=crop.farm_id if crop else None,
        farm_name=crop.farm.name if crop and crop.farm else None,
        activity_type=activity.activity_type,
        title=activity.title,
        description=activity.description,
        scheduled_date=activity.scheduled_date,
        completed_at=activity.completed_at,
        status=activity.status,
        created_at=activity.created_at,
        updated_at=activity.updated_at,
    )


def list_crops_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    farm_id: Optional[uuid.UUID] = None,
    season: Optional[str] = None,
    status_filter: Optional[str] = None,
    offset: int = 0,
    limit: int = 50,
) -> List[CropResponse]:
    """Return crops strictly belonging to the authenticated farmer."""
    user_uuid = uuid.UUID(current_user.user_id)
    stmt = (
        select(Crop)
        .options(joinedload(Crop.farm))
        .where(Crop.user_id == user_uuid)
    )
    if farm_id:
        stmt = stmt.where(Crop.farm_id == farm_id)
    if season:
        stmt = stmt.where(Crop.season == season)
    if status_filter:
        stmt = stmt.where(Crop.status == status_filter)

    stmt = stmt.order_by(Crop.sowing_date.desc(), Crop.created_at.desc()).offset(offset).limit(limit)
    crops = list(db.scalars(stmt).all())
    return [serialize_crop(crop) for crop in crops]


def create_crop_for_user(
    current_user: AuthenticatedUser,
    payload: CropCreateRequest,
    db: Session,
) -> CropResponse:
    """Create a crop cycle on a farm owned by the authenticated farmer."""
    user_uuid = uuid.UUID(current_user.user_id)
    farm_repo = UserOwnedRepository(Farm, db)
    farm = farm_repo.get_owned_or_raise(payload.farm_id, user_uuid)

    if payload.planted_area_acres > farm.area_acres:
        raise AppError(
            message=(
                f"Planted area ({payload.planted_area_acres} acres) cannot exceed "
                f"farm total area ({farm.area_acres} acres)"
            ),
            status_code=422,
            code="validation_error",
        )

    crop = Crop(
        user_id=user_uuid,
        farm_id=farm.id,
        crop_name=payload.crop_name,
        variety=payload.variety,
        season=payload.season,
        sowing_date=payload.sowing_date,
        expected_harvest_date=payload.expected_harvest_date,
        planted_area_acres=payload.planted_area_acres,
        growth_stage=payload.growth_stage,
        status=payload.status,
        expected_yield_quintals=payload.expected_yield_quintals,
        notes=payload.notes,
    )
    crop_repo = UserOwnedRepository(Crop, db)
    created = crop_repo.create(crop)
    created.farm = farm
    return serialize_crop(created)


def get_crop_for_user(
    crop_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> CropResponse:
    """Fetch a single crop record while enforcing user ownership."""
    crop_repo = UserOwnedRepository(Crop, db)
    crop = crop_repo.get_owned_or_raise(crop_id, uuid.UUID(current_user.user_id))
    return serialize_crop(crop)


def update_crop_for_user(
    crop_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: CropUpdateRequest,
    db: Session,
) -> CropResponse:
    """Update a crop record after verifying farmer ownership."""
    user_uuid = uuid.UUID(current_user.user_id)
    crop_repo = UserOwnedRepository(Crop, db)
    crop = crop_repo.get_owned_or_raise(crop_id, user_uuid)

    if crop.farm and payload.planted_area_acres > crop.farm.area_acres:
        raise AppError(
            message=(
                f"Planted area ({payload.planted_area_acres} acres) cannot exceed "
                f"farm total area ({crop.farm.area_acres} acres)"
            ),
            status_code=422,
            code="validation_error",
        )

    crop.crop_name = payload.crop_name
    crop.variety = payload.variety
    crop.season = payload.season
    crop.sowing_date = payload.sowing_date
    crop.expected_harvest_date = payload.expected_harvest_date
    crop.actual_harvest_date = payload.actual_harvest_date
    crop.planted_area_acres = payload.planted_area_acres
    crop.growth_stage = payload.growth_stage
    crop.status = payload.status
    crop.expected_yield_quintals = payload.expected_yield_quintals
    crop.notes = payload.notes

    db.commit()
    db.refresh(crop)
    return serialize_crop(crop)


def delete_crop_for_user(
    crop_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    """Delete a crop record after verifying farmer ownership."""
    crop_repo = UserOwnedRepository(Crop, db)
    crop_repo.delete_for_user(crop_id, uuid.UUID(current_user.user_id))


def list_activities_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    crop_id: Optional[uuid.UUID] = None,
    status_filter: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    offset: int = 0,
    limit: int = 100,
) -> List[CropActivityResponse]:
    """Return farming activities strictly owned by the authenticated farmer."""
    user_uuid = uuid.UUID(current_user.user_id)
    stmt = (
        select(CropActivity)
        .options(joinedload(CropActivity.crop).joinedload(Crop.farm))
        .where(CropActivity.user_id == user_uuid)
    )
    if crop_id:
        stmt = stmt.where(CropActivity.crop_id == crop_id)
    if status_filter:
        stmt = stmt.where(CropActivity.status == status_filter)
    if date_from:
        stmt = stmt.where(CropActivity.scheduled_date >= date_from)
    if date_to:
        stmt = stmt.where(CropActivity.scheduled_date <= date_to)

    stmt = stmt.order_by(CropActivity.scheduled_date.asc(), CropActivity.created_at.asc()).offset(offset).limit(limit)
    activities = list(db.scalars(stmt).all())
    return [serialize_activity(act) for act in activities]


def create_activity_for_user(
    current_user: AuthenticatedUser,
    payload: CropActivityCreateRequest,
    db: Session,
) -> CropActivityResponse:
    """Create a farming activity on a farmer-owned crop."""
    user_uuid = uuid.UUID(current_user.user_id)
    crop_repo = UserOwnedRepository(Crop, db)
    crop = crop_repo.get_owned_or_raise(payload.crop_id, user_uuid)

    completed_at = datetime.now(timezone.utc) if payload.status == "completed" else None
    activity = CropActivity(
        user_id=user_uuid,
        crop_id=crop.id,
        activity_type=payload.activity_type,
        title=payload.title,
        description=payload.description,
        scheduled_date=payload.scheduled_date,
        completed_at=completed_at,
        status=payload.status,
    )
    act_repo = UserOwnedRepository(CropActivity, db)
    created = act_repo.create(activity)
    created.crop = crop
    return serialize_activity(created)


def update_activity_for_user(
    activity_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: CropActivityUpdateRequest,
    db: Session,
) -> CropActivityResponse:
    """Update or mark complete a farming activity after verifying ownership."""
    user_uuid = uuid.UUID(current_user.user_id)
    act_repo = UserOwnedRepository(CropActivity, db)
    activity = act_repo.get_owned_or_raise(activity_id, user_uuid)

    activity.activity_type = payload.activity_type
    activity.title = payload.title
    activity.description = payload.description
    activity.scheduled_date = payload.scheduled_date
    if payload.status == "completed" and activity.completed_at is None:
        activity.completed_at = datetime.now(timezone.utc)
    elif payload.status != "completed":
        activity.completed_at = None
    activity.status = payload.status

    db.commit()
    db.refresh(activity)
    return serialize_activity(activity)


def delete_activity_for_user(
    activity_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    """Delete a farming activity after verifying ownership."""
    act_repo = UserOwnedRepository(CropActivity, db)
    act_repo.delete_for_user(activity_id, uuid.UUID(current_user.user_id))

import uuid
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import AuthenticatedUser
from app.models.farm import Farm
from app.models.user_profile import UserProfile
from app.repositories.base import UserOwnedRepository
from app.schemas.farm import FarmCreateRequest, FarmUpdateRequest, compute_area_acres


def _ensure_user_profile_for_fk(current_user: AuthenticatedUser, db: Session) -> uuid.UUID:
    user_uuid = uuid.UUID(current_user.user_id)
    profile = db.get(UserProfile, user_uuid)
    if profile is None:
        raise NotFoundError(
            "Farmer profile not found. Complete registration or profile setup before adding farms."
        )
    return user_uuid


def list_farms_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    district: Optional[str] = None,
    is_active: Optional[bool] = None,
    offset: int = 0,
    limit: int = 20,
) -> List[Farm]:
    """Return farms strictly belonging to the authenticated farmer."""
    user_uuid = uuid.UUID(current_user.user_id)
    stmt = select(Farm).where(Farm.user_id == user_uuid)
    if district:
        stmt = stmt.where(Farm.district == district.strip())
    if is_active is not None:
        stmt = stmt.where(Farm.is_active == is_active)
    stmt = stmt.order_by(Farm.created_at.desc()).offset(offset).limit(limit)
    return list(db.scalars(stmt).all())


def create_farm_for_user(
    current_user: AuthenticatedUser,
    payload: FarmCreateRequest,
    db: Session,
) -> Farm:
    """Create a farm parcel owned by the authenticated farmer."""
    user_uuid = _ensure_user_profile_for_fk(current_user, db)
    profile = db.get(UserProfile, user_uuid)

    farm = Farm(
        user_id=user_uuid,
        name=payload.name,
        survey_number=payload.survey_number,
        location=payload.location,
        district=payload.district or (profile.district if profile and profile.district else "Karnataka"),
        taluk=payload.taluk or (profile.taluk if profile and profile.taluk else payload.location),
        village=payload.village or (profile.village if profile else None),
        agro_climatic_zone=payload.agro_climatic_zone or (profile.agro_climatic_zone if profile else None),
        land_area=payload.land_area,
        area_unit=payload.area_unit,
        area_acres=compute_area_acres(payload.land_area, payload.area_unit),
        soil_type=payload.soil_type,
        irrigation_type=payload.irrigation_type,
        latitude=payload.latitude,
        longitude=payload.longitude,
        is_active=True,
    )
    repo = UserOwnedRepository(Farm, db)
    return repo.create(farm)


def get_farm_for_user(
    farm_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> Farm:
    """Fetch a farm parcel while enforcing ownership."""
    repo = UserOwnedRepository(Farm, db)
    return repo.get_owned_or_raise(farm_id, uuid.UUID(current_user.user_id))


def update_farm_for_user(
    farm_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: FarmUpdateRequest,
    db: Session,
) -> Farm:
    """Update a farm parcel after verifying ownership."""
    repo = UserOwnedRepository(Farm, db)
    farm = repo.get_owned_or_raise(farm_id, uuid.UUID(current_user.user_id))

    farm.name = payload.name
    farm.survey_number = payload.survey_number
    farm.location = payload.location
    if payload.district:
        farm.district = payload.district
    if payload.taluk:
        farm.taluk = payload.taluk
    farm.village = payload.village
    farm.agro_climatic_zone = payload.agro_climatic_zone
    farm.land_area = payload.land_area
    farm.area_unit = payload.area_unit
    farm.area_acres = compute_area_acres(payload.land_area, payload.area_unit)
    farm.soil_type = payload.soil_type
    farm.irrigation_type = payload.irrigation_type
    farm.latitude = payload.latitude
    farm.longitude = payload.longitude
    farm.is_active = payload.is_active

    db.commit()
    db.refresh(farm)
    return farm


def delete_farm_for_user(
    farm_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    """Delete a farm parcel after verifying ownership."""
    repo = UserOwnedRepository(Farm, db)
    repo.delete_for_user(farm_id, uuid.UUID(current_user.user_id))

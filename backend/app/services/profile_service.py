import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import AuthenticatedUser
from app.models.farm import Farm
from app.models.user_profile import UserProfile
from app.schemas.farm import compute_area_acres
from app.schemas.profile import (
    FarmerOnboardingRequest,
    FarmerOnboardingResponse,
    UserProfileUpdateRequest,
)


def get_profile_for_user(
    current_user: AuthenticatedUser,
    db: Session,
) -> Optional[UserProfile]:
    """Return the authenticated user's profile if initialized."""
    user_uuid = uuid.UUID(current_user.user_id)
    return db.get(UserProfile, user_uuid)


def require_profile_for_user(
    current_user: AuthenticatedUser,
    db: Session,
) -> UserProfile:
    """Return the authenticated user's profile or raise 404 if not created yet."""
    profile = get_profile_for_user(current_user, db)
    if profile is None:
        raise NotFoundError("Farmer profile has not been created yet")
    return profile


def upsert_user_profile(
    current_user: AuthenticatedUser,
    payload: UserProfileUpdateRequest,
    db: Session,
    mark_onboarded: Optional[bool] = None,
) -> UserProfile:
    """Create or update the profile bound strictly to the authenticated Supabase user ID."""
    user_uuid = uuid.UUID(current_user.user_id)
    profile = db.get(UserProfile, user_uuid)

    if profile is None:
        profile = UserProfile(
            id=user_uuid,
            email=current_user.email,
            full_name=payload.full_name,
            phone=payload.phone,
            preferred_language=payload.preferred_language,
            state=payload.state,
            district=payload.district,
            taluk=payload.taluk,
            village=payload.village,
            agro_climatic_zone=payload.agro_climatic_zone,
            farming_experience_years=payload.farming_experience_years,
            farmer_category=payload.farmer_category,
            onboarding_completed=bool(mark_onboarded) if mark_onboarded is not None else False,
        )
        db.add(profile)
    else:
        profile.full_name = payload.full_name
        if current_user.email:
            profile.email = current_user.email
        profile.phone = payload.phone
        profile.preferred_language = payload.preferred_language
        profile.state = payload.state
        profile.district = payload.district
        profile.taluk = payload.taluk
        profile.village = payload.village
        profile.agro_climatic_zone = payload.agro_climatic_zone
        profile.farming_experience_years = payload.farming_experience_years
        profile.farmer_category = payload.farmer_category
        if mark_onboarded is not None:
            profile.onboarding_completed = mark_onboarded

    db.commit()
    db.refresh(profile)
    return profile


def complete_farmer_onboarding(
    current_user: AuthenticatedUser,
    payload: FarmerOnboardingRequest,
    db: Session,
) -> FarmerOnboardingResponse:
    """Persist farmer profile + initial farm parcel atomically for the authenticated user."""
    user_uuid = uuid.UUID(current_user.user_id)
    profile = db.get(UserProfile, user_uuid)

    if profile is None:
        profile = UserProfile(
            id=user_uuid,
            email=current_user.email,
            full_name=payload.profile.full_name,
            phone=payload.profile.phone,
            preferred_language=payload.profile.preferred_language,
            state=payload.profile.state,
            district=payload.profile.district,
            taluk=payload.profile.taluk,
            village=payload.profile.village,
            agro_climatic_zone=payload.profile.agro_climatic_zone,
            farming_experience_years=payload.profile.farming_experience_years,
            farmer_category=payload.profile.farmer_category,
            onboarding_completed=True,
        )
        db.add(profile)
        db.flush()
    else:
        profile.full_name = payload.profile.full_name
        if current_user.email:
            profile.email = current_user.email
        profile.phone = payload.profile.phone
        profile.preferred_language = payload.profile.preferred_language
        profile.state = payload.profile.state
        profile.district = payload.profile.district
        profile.taluk = payload.profile.taluk
        profile.village = payload.profile.village
        profile.agro_climatic_zone = payload.profile.agro_climatic_zone
        profile.farming_experience_years = payload.profile.farming_experience_years
        profile.farmer_category = payload.profile.farmer_category
        profile.onboarding_completed = True

    farm_data = payload.farm
    farm = Farm(
        user_id=user_uuid,
        name=farm_data.name,
        survey_number=farm_data.survey_number,
        location=farm_data.location,
        district=farm_data.district or payload.profile.district,
        taluk=farm_data.taluk or payload.profile.taluk or payload.profile.district,
        village=farm_data.village or payload.profile.village,
        agro_climatic_zone=farm_data.agro_climatic_zone or payload.profile.agro_climatic_zone,
        land_area=farm_data.land_area,
        area_unit=farm_data.area_unit,
        area_acres=compute_area_acres(farm_data.land_area, farm_data.area_unit),
        soil_type=farm_data.soil_type,
        irrigation_type=farm_data.irrigation_type,
        latitude=farm_data.latitude,
        longitude=farm_data.longitude,
        is_active=True,
    )
    db.add(farm)
    db.commit()
    db.refresh(profile)
    db.refresh(farm)

    return FarmerOnboardingResponse(profile=profile, farm=farm)

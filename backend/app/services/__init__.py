"""Business logic services."""

from app.services.auth_service import login_farmer, logout_farmer, register_farmer
from app.services.farm_service import (
    create_farm_for_user,
    delete_farm_for_user,
    get_farm_for_user,
    list_farms_for_user,
    update_farm_for_user,
)
from app.services.health_service import get_api_info, get_health_status
from app.services.profile_service import (
    complete_farmer_onboarding,
    get_profile_for_user,
    require_profile_for_user,
    upsert_user_profile,
)

__all__ = [
    "complete_farmer_onboarding",
    "create_farm_for_user",
    "delete_farm_for_user",
    "get_api_info",
    "get_farm_for_user",
    "get_health_status",
    "get_profile_for_user",
    "list_farms_for_user",
    "login_farmer",
    "logout_farmer",
    "register_farmer",
    "require_profile_for_user",
    "update_farm_for_user",
    "upsert_user_profile",
]

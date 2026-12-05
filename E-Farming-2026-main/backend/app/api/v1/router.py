from fastapi import APIRouter

from app.api.v1 import (
    assistant,
    auth,
    crop_doctor,
    crops,
    experts,
    farms,
    finance,
    health,
    market,
    notifications,
    profile,
    reports,
    schemes,
    soil,
    voice,
    weather,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(farms.router)
api_router.include_router(crops.router)
api_router.include_router(assistant.router)
api_router.include_router(weather.router)
api_router.include_router(market.router)
api_router.include_router(soil.router)
api_router.include_router(crop_doctor.router)
api_router.include_router(finance.router)
api_router.include_router(reports.router)
api_router.include_router(experts.router)
api_router.include_router(notifications.router)
api_router.include_router(schemes.router)
api_router.include_router(voice.router)

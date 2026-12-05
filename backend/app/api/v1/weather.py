from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.weather import CurrentWeatherResponse, WeatherForecastResponse
from app.services.weather_service import get_current_weather, get_weather_forecast

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get(
    "/current",
    response_model=CurrentWeatherResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get Current Weather",
)
def read_current_weather(
    farm_id: Optional[UUID] = Query(default=None),
    location: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    taluk: Optional[str] = Query(default=None),
    lat: Optional[float] = Query(default=None, ge=-90, le=90),
    lon: Optional[float] = Query(default=None, ge=-180, le=180),
    refresh: bool = Query(default=False),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CurrentWeatherResponse:
    """Fetch current weather observations/nowcast from Open-Meteo for a farm or location."""
    return get_current_weather(
        current_user=current_user,
        db=db,
        settings=settings,
        farm_id=farm_id,
        location=location,
        district=district,
        taluk=taluk,
        lat=lat,
        lon=lon,
        refresh=refresh,
    )


@router.get(
    "/forecast",
    response_model=WeatherForecastResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get 7-Day Weather Forecast, Alerts & Farming Actions",
)
def read_weather_forecast(
    farm_id: Optional[UUID] = Query(default=None),
    location: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    taluk: Optional[str] = Query(default=None),
    lat: Optional[float] = Query(default=None, ge=-90, le=90),
    lon: Optional[float] = Query(default=None, ge=-180, le=180),
    days: int = Query(default=7, ge=1, le=7),
    refresh: bool = Query(default=False),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> WeatherForecastResponse:
    """Fetch 7-day forecast, weather threshold alerts, and crop-aware farming suggestions."""
    return get_weather_forecast(
        current_user=current_user,
        db=db,
        settings=settings,
        days_count=days,
        farm_id=farm_id,
        location=location,
        district=district,
        taluk=taluk,
        lat=lat,
        lon=lon,
        refresh=refresh,
    )

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.languages import LanguageCode
from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.weather import CurrentWeatherResponse, WeatherForecastResponse
from app.services.localization_service import localize_texts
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
    language: Optional[LanguageCode] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> WeatherForecastResponse:
    """Fetch 7-day forecast, weather threshold alerts, and crop-aware farming suggestions."""
    res = get_weather_forecast(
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
    if language and language != "en":
        texts = (
            [a.title for a in res.alerts]
            + [a.description for a in res.alerts]
            + [f.title for f in res.farming_actions]
            + [f.rationale for f in res.farming_actions]
        )
        if texts:
            tr = localize_texts(texts, language, settings)
            na = len(res.alerts)
            nf = len(res.farming_actions)
            for i, alert in enumerate(res.alerts):
                alert.title = tr[i]
                alert.description = tr[na + i]
            for j, act in enumerate(res.farming_actions):
                act.title = tr[2 * na + j]
                act.rationale = tr[2 * na + nf + j]
    return res

import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError, ServiceUnavailableError
from app.core.security import AuthenticatedUser
from app.models.crop import Crop
from app.models.farm import Farm
from app.models.user_profile import UserProfile
from app.repositories.base import UserOwnedRepository
from app.schemas.weather import (
    CurrentWeatherResponse,
    DailyForecastItem,
    WeatherForecastResponse,
    WeatherLocationInfo,
)
from app.services.weather_action_engine import (
    derive_weather_alerts,
    generate_weather_actions,
)
from app.services.weather_provider import (
    OPEN_METEO_PROVIDER_NAME,
    OPEN_METEO_PROVIDER_URL,
    decode_wmo_code,
    fetch_open_meteo_weather,
    geocode_location,
)

OBSERVATION_NOTE = (
    "Current conditions reflect near-real-time model/station estimates from Open-Meteo "
    "at the reported observation timestamp; local plot microclimate may differ."
)
FORECAST_UNCERTAINTY_NOTE = (
    "Weather forecasts are probabilistic model estimates and are not guaranteed. "
    "Re-check updated forecasts before spraying, irrigation, or harvest decisions."
)
ALERT_SOURCE_NOTE = (
    "Threshold alerts are derived from Open-Meteo forecast metrics. For official severe storm "
    "or cyclone warnings, verify India Meteorological Department (IMD) bulletins at mausam.imd.gov.in."
)


def _resolve_location(
    current_user: AuthenticatedUser,
    db: Session,
    farm_id: Optional[uuid.UUID],
    location: Optional[str],
    district: Optional[str],
    taluk: Optional[str],
    lat: Optional[float],
    lon: Optional[float],
) -> WeatherLocationInfo:
    user_uuid = uuid.UUID(current_user.user_id)

    if (lat is None) != (lon is None):
        raise AppError(
            "Both lat and lon must be provided together",
            status_code=422,
            code="validation_error",
        )

    if farm_id is not None:
        farm = UserOwnedRepository(Farm, db).get_owned_or_raise(farm_id, user_uuid)
        if farm.latitude is not None and farm.longitude is not None:
            return WeatherLocationInfo(
                label=f"{farm.name} ({farm.taluk}, {farm.district})",
                district=farm.district,
                taluk=farm.taluk,
                latitude=float(farm.latitude),
                longitude=float(farm.longitude),
                farm_id=str(farm.id),
                resolution_level="farm_coordinates",
                fallback_used=False,
            )
        query = ", ".join(part for part in [farm.taluk, farm.district, "Karnataka", "India"] if part and part.strip())
        geo = geocode_location(
            query,
            district=farm.district,
            taluk=farm.taluk,
            state="Karnataka",
        )
        geo_label = f"{geo['label']} - district fallback" if geo.get("fallback_used") else geo["label"]
        return WeatherLocationInfo(
            label=f"{farm.name} ({geo_label})",
            district=farm.district,
            taluk=farm.taluk,
            latitude=geo["latitude"],
            longitude=geo["longitude"],
            timezone=geo["timezone"],
            farm_id=str(farm.id),
            resolution_level=geo.get("resolution_level"),
            fallback_used=bool(geo.get("fallback_used", False)),
        )

    if lat is not None and lon is not None:
        return WeatherLocationInfo(
            label=location.strip() if location and location.strip() else f"{lat:.4f}, {lon:.4f}",
            district=district.strip() if district else None,
            taluk=taluk.strip() if taluk else None,
            latitude=float(lat),
            longitude=float(lon),
            resolution_level="coordinates",
            fallback_used=False,
        )

    if location and location.strip():
        geo = geocode_location(
            location.strip(),
            district=district.strip() if district else None,
            taluk=taluk.strip() if taluk else None,
        )
        geo_label = f"{geo['label']} (district fallback)" if geo.get("fallback_used") else geo["label"]
        return WeatherLocationInfo(
            label=geo_label,
            district=district.strip() if district else None,
            taluk=taluk.strip() if taluk else None,
            latitude=geo["latitude"],
            longitude=geo["longitude"],
            timezone=geo["timezone"],
            resolution_level=geo.get("resolution_level"),
            fallback_used=bool(geo.get("fallback_used", False)),
        )

    if district and district.strip():
        parts = [p.strip() for p in [taluk, district, "Karnataka", "India"] if p and p.strip()]
        geo = geocode_location(
            ", ".join(parts),
            district=district.strip(),
            taluk=taluk.strip() if taluk else None,
            state="Karnataka",
        )
        geo_label = f"{geo['label']} (district fallback)" if geo.get("fallback_used") else geo["label"]
        return WeatherLocationInfo(
            label=geo_label,
            district=district.strip(),
            taluk=taluk.strip() if taluk else None,
            latitude=geo["latitude"],
            longitude=geo["longitude"],
            timezone=geo["timezone"],
            resolution_level=geo.get("resolution_level"),
            fallback_used=bool(geo.get("fallback_used", False)),
        )

    # Fall back to authenticated user's primary farm or profile district
    primary_farm = db.scalar(
        select(Farm).where(Farm.user_id == user_uuid).order_by(Farm.created_at.desc())
    )
    if primary_farm is not None:
        return _resolve_location(
            current_user=current_user,
            db=db,
            farm_id=primary_farm.id,
            location=None,
            district=None,
            taluk=None,
            lat=None,
            lon=None,
        )

    profile = db.get(UserProfile, user_uuid)
    if profile and profile.district:
        parts = [p for p in [profile.taluk, profile.district, profile.state, "India"] if p]
        geo = geocode_location(
            ", ".join(parts),
            district=profile.district,
            taluk=profile.taluk,
            state=profile.state or "Karnataka",
        )
        geo_label = f"{geo['label']} (district fallback)" if geo.get("fallback_used") else geo["label"]
        return WeatherLocationInfo(
            label=geo_label,
            district=profile.district,
            taluk=profile.taluk,
            latitude=geo["latitude"],
            longitude=geo["longitude"],
            timezone=geo["timezone"],
            resolution_level=geo.get("resolution_level"),
            fallback_used=bool(geo.get("fallback_used", False)),
        )

    raise AppError(
        message="Provide farm_id, location, district, or lat/lon coordinates to query weather.",
        status_code=422,
        code="validation_error",
    )


def _parse_iso_datetime(raw: Optional[str]) -> datetime:
    if not raw:
        return datetime.now(timezone.utc)
    try:
        parsed = datetime.fromisoformat(raw)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.now(timezone.utc)


def _extract_current_weather(
    payload: Dict[str, Any],
    loc: WeatherLocationInfo,
    cached: bool,
    fetched_at: datetime,
) -> CurrentWeatherResponse:
    current_block = payload.get("current")
    if not isinstance(current_block, dict) or not current_block:
        raise ServiceUnavailableError(
            message="Weather provider did not return current weather observations.",
            code="weather_incomplete_data",
        )

    weather_code = current_block.get("weather_code")
    rainfall_val = current_block.get("rain")
    if rainfall_val is None:
        rainfall_val = current_block.get("precipitation")

    wind_dir = current_block.get("wind_direction_10m")

    return CurrentWeatherResponse(
        provider=OPEN_METEO_PROVIDER_NAME,
        provider_url=OPEN_METEO_PROVIDER_URL,
        location=loc,
        observed_at=_parse_iso_datetime(current_block.get("time")),
        fetched_at=fetched_at,
        cached=cached,
        temperature_c=current_block.get("temperature_2m"),
        apparent_temperature_c=current_block.get("apparent_temperature"),
        humidity_pct=current_block.get("relative_humidity_2m"),
        rainfall_mm=rainfall_val,
        wind_speed_kph=current_block.get("wind_speed_10m"),
        wind_direction_deg=int(wind_dir) if wind_dir is not None else None,
        weather_code=int(weather_code) if weather_code is not None else None,
        condition=decode_wmo_code(weather_code),
        observation_note=OBSERVATION_NOTE,
    )


def _safe_idx(values: Optional[List[Any]], idx: int) -> Any:
    if not isinstance(values, list) or idx >= len(values):
        return None
    return values[idx]


def get_current_weather(
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
    farm_id: Optional[uuid.UUID] = None,
    location: Optional[str] = None,
    district: Optional[str] = None,
    taluk: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    refresh: bool = False,
) -> CurrentWeatherResponse:
    """Return current weather conditions for the requested farm or location."""
    loc = _resolve_location(current_user, db, farm_id, location, district, taluk, lat, lon)
    payload, cached, fetched_at = fetch_open_meteo_weather(
        latitude=loc.latitude,
        longitude=loc.longitude,
        days=7,
        ttl_seconds=settings.WEATHER_CACHE_TTL_SECONDS,
        bypass_cache=refresh,
    )
    return _extract_current_weather(payload, loc, cached, fetched_at)


def get_weather_forecast(
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
    days_count: int = 7,
    farm_id: Optional[uuid.UUID] = None,
    location: Optional[str] = None,
    district: Optional[str] = None,
    taluk: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    refresh: bool = False,
) -> WeatherForecastResponse:
    """Return 7-day forecast, threshold alerts, and crop-aware farming actions."""
    loc = _resolve_location(current_user, db, farm_id, location, district, taluk, lat, lon)
    payload, cached, fetched_at = fetch_open_meteo_weather(
        latitude=loc.latitude,
        longitude=loc.longitude,
        days=days_count,
        ttl_seconds=settings.WEATHER_CACHE_TTL_SECONDS,
        bypass_cache=refresh,
    )

    daily = payload.get("daily")
    if not isinstance(daily, dict) or not daily.get("time"):
        raise ServiceUnavailableError(
            message="Weather provider did not return daily forecast series.",
            code="weather_incomplete_data",
        )

    dates = daily["time"]
    forecast_days: List[DailyForecastItem] = []
    for idx, date_str in enumerate(dates):
        code = _safe_idx(daily.get("weather_code"), idx)
        forecast_days.append(
            DailyForecastItem(
                forecast_date=date.fromisoformat(date_str),
                temp_min_c=_safe_idx(daily.get("temperature_2m_min"), idx),
                temp_max_c=_safe_idx(daily.get("temperature_2m_max"), idx),
                humidity_mean_pct=_safe_idx(daily.get("relative_humidity_2m_mean"), idx),
                precipitation_mm=_safe_idx(daily.get("precipitation_sum"), idx),
                precipitation_probability_pct=_safe_idx(
                    daily.get("precipitation_probability_max"), idx
                ),
                wind_speed_max_kph=_safe_idx(daily.get("wind_speed_10m_max"), idx),
                weather_code=int(code) if code is not None else None,
                condition=decode_wmo_code(code),
            )
        )

    current_obs: Optional[CurrentWeatherResponse] = None
    if isinstance(payload.get("current"), dict) and payload.get("current"):
        current_obs = _extract_current_weather(payload, loc, cached, fetched_at)

    # Fetch farmer's active crops (isolated strictly to authenticated user_id)
    user_uuid = uuid.UUID(current_user.user_id)
    crop_stmt = select(Crop.crop_name).where(Crop.user_id == user_uuid)
    if farm_id is not None:
        crop_stmt = crop_stmt.where(Crop.farm_id == farm_id)
    crop_names = list(db.scalars(crop_stmt).all())

    alerts = derive_weather_alerts(current_obs, forecast_days)
    actions = generate_weather_actions(loc, crop_names, forecast_days)

    return WeatherForecastResponse(
        provider=OPEN_METEO_PROVIDER_NAME,
        provider_url=OPEN_METEO_PROVIDER_URL,
        location=loc,
        fetched_at=fetched_at,
        cached=cached,
        days=forecast_days,
        alerts=alerts,
        alert_source_note=ALERT_SOURCE_NOTE,
        farming_actions=actions,
        uncertainty_notice=FORECAST_UNCERTAINTY_NOTE,
    )

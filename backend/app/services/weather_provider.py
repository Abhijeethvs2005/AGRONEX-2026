import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.exceptions import AppError, NotFoundError, ServiceUnavailableError
from app.core.logging import get_logger

logger = get_logger(__name__)

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
OPEN_METEO_PROVIDER_NAME = "Open-Meteo (ECMWF / GFS / ICON Blend)"
OPEN_METEO_PROVIDER_URL = "https://open-meteo.com/"

WMO_WEATHER_LABELS: Dict[int, str] = {
    0: "Clear Sky",
    1: "Mainly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing Rime Fog",
    51: "Light Drizzle",
    53: "Moderate Drizzle",
    55: "Dense Drizzle",
    61: "Slight Rain",
    63: "Moderate Rain",
    65: "Heavy Rain",
    71: "Slight Snow",
    80: "Slight Rain Showers",
    81: "Moderate Rain Showers",
    82: "Violent Rain Showers",
    95: "Thunderstorm",
    96: "Thunderstorm with Hail",
    99: "Severe Thunderstorm with Hail",
}


def decode_wmo_code(code: Optional[int]) -> str:
    """Translate WMO weather code to a human-readable condition string."""
    if code is None:
        return "Condition Unavailable"
    return WMO_WEATHER_LABELS.get(int(code), f"Weather Code {code}")


class WeatherTTLCache:
    """Thread-safe-enough in-memory TTL cache for geocoding and weather responses."""

    def __init__(self) -> None:
        self._store: Dict[str, Tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.monotonic() >= expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        self._store[key] = (time.monotonic() + max(1, ttl_seconds), value)

    def clear(self) -> None:
        self._store.clear()


weather_cache = WeatherTTLCache()


def geocode_location(query: str, ttl_seconds: int = 86400) -> Dict[str, Any]:
    """Resolve a location string (e.g., 'Mandya, Karnataka') to coordinates via Open-Meteo."""
    cleaned = query.strip()
    if len(cleaned) < 2:
        raise AppError("Location query must contain at least 2 characters", status_code=422, code="validation_error")

    cache_key = f"geo:{cleaned.lower()}"
    cached = weather_cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        response = httpx.get(
            OPEN_METEO_GEOCODING_URL,
            params={"name": cleaned, "count": 5, "language": "en", "format": "json"},
            timeout=8.0,
        )
        response.raise_for_status()
        payload = response.json()
    except httpx.HTTPError as exc:
        logger.warning("Open-Meteo geocoding failed: %s", exc.__class__.__name__)
        raise ServiceUnavailableError(
            message="Unable to reach weather geocoding service.",
            code="weather_provider_unavailable",
        ) from exc

    results = payload.get("results") or []
    if not results:
        raise NotFoundError(f"Could not find geographic coordinates for location '{cleaned}'")

    # Prefer matches in Karnataka / India when multiple results exist
    best = next(
        (
            r
            for r in results
            if r.get("country_code") == "IN"
            and "karnataka" in str(r.get("admin1", "")).lower()
        ),
        next((r for r in results if r.get("country_code") == "IN"), results[0]),
    )

    resolved = {
        "label": ", ".join(
            part for part in [best.get("name"), best.get("admin1"), best.get("country")] if part
        ),
        "latitude": float(best["latitude"]),
        "longitude": float(best["longitude"]),
        "timezone": best.get("timezone") or "Asia/Kolkata",
    }
    weather_cache.set(cache_key, resolved, ttl_seconds=ttl_seconds)
    return resolved


def fetch_open_meteo_weather(
    latitude: float,
    longitude: float,
    days: int = 7,
    ttl_seconds: int = 900,
    bypass_cache: bool = False,
) -> Tuple[Dict[str, Any], bool, datetime]:
    """Fetch current + 7-day forecast payload from Open-Meteo with TTL caching."""
    bounded_days = max(1, min(7, int(days)))
    cache_key = f"wx:{latitude:.4f}:{longitude:.4f}:{bounded_days}"

    if not bypass_cache:
        cached = weather_cache.get(cache_key)
        if cached is not None:
            payload, fetched_at = cached
            return payload, True, fetched_at

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": "Asia/Kolkata",
        "forecast_days": bounded_days,
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "precipitation,rain,weather_code,wind_speed_10m,wind_direction_10m"
        ),
        "daily": (
            "weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_sum,precipitation_probability_max,"
            "wind_speed_10m_max,relative_humidity_2m_mean"
        ),
    }

    try:
        response = httpx.get(OPEN_METEO_FORECAST_URL, params=params, timeout=10.0)
        response.raise_for_status()
        payload = response.json()
    except httpx.HTTPError as exc:
        logger.warning("Open-Meteo forecast request failed: %s", exc.__class__.__name__)
        raise ServiceUnavailableError(
            message="Weather provider (Open-Meteo) is temporarily unavailable.",
            code="weather_provider_unavailable",
        ) from exc
    except ValueError as exc:
        logger.warning("Open-Meteo returned invalid JSON")
        raise ServiceUnavailableError(
            message="Weather provider returned an unreadable response.",
            code="weather_invalid_response",
        ) from exc

    if "current" not in payload and "daily" not in payload:
        raise ServiceUnavailableError(
            message="Weather provider response did not contain current or forecast data.",
            code="weather_incomplete_data",
        )

    fetched_at = datetime.now(timezone.utc)
    weather_cache.set(cache_key, (payload, fetched_at), ttl_seconds=ttl_seconds)
    return payload, False, fetched_at

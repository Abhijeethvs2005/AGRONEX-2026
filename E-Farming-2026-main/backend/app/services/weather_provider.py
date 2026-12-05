import re
import time
import unicodedata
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

# Verified Open-Meteo place-name aliases for Karnataka districts, headquarters, and common spelling variants.
KARNATAKA_PLACE_ALIASES: Dict[str, List[str]] = {
    "bagalkote": ["Bagalkot"],
    "ballari": ["Ballari", "Bellary"],
    "bellary": ["Ballari"],
    "belagavi": ["Belagavi"],
    "belgaum": ["Belagavi"],
    "bengaluru": ["Bengaluru"],
    "bangalore": ["Bengaluru"],
    "bengaluru rural": ["Devanahalli", "Doddaballapur", "Bengaluru"],
    "bangalore rural": ["Devanahalli", "Bengaluru"],
    "bengaluru urban": ["Bengaluru"],
    "bangalore urban": ["Bengaluru"],
    "chamarajanagar": ["Chamrajnagar", "Chamarajanagar"],
    "chamrajnagar": ["Chamrajnagar"],
    "chikkaballapur": ["Chik Ballapur", "Chikballapur"],
    "chikkaballapura": ["Chik Ballapur", "Chikballapur"],
    "chikballapur": ["Chik Ballapur", "Chikballapur"],
    "chikkamagaluru": ["Chikkamagaluru", "Chikmagalur"],
    "chikmagalur": ["Chikkamagaluru"],
    "dakshina kannada": ["Mangaluru"],
    "davanagere": ["Davangere"],
    "gulbarga": ["Kalaburagi"],
    "kalaburagi": ["Kalaburagi"],
    "hosapete": ["Hosapete"],
    "hospet": ["Hosapete"],
    "hubballi": ["Hubli", "Hubballi"],
    "hubli": ["Hubli", "Hubballi"],
    "kodagu": ["Madikeri"],
    "coorg": ["Madikeri"],
    "mangalore": ["Mangaluru"],
    "mangaluru": ["Mangaluru"],
    "mysore": ["Mysuru", "Mysore"],
    "mysuru": ["Mysuru", "Mysore"],
    "ramanagara": ["Closepet", "Channapatna"],
    "ramanagaram": ["Closepet", "Channapatna"],
    "shimoga": ["Shivamogga"],
    "shivamogga": ["Shivamogga"],
    "thirthahalli": ["Tirthahalli"],
    "tumkur": ["Tumakuru", "Tumkur"],
    "tumakuru": ["Tumakuru", "Tumkur"],
    "uttara kannada": ["Karwar"],
    "bijapur": ["Bijapur"],
    "vijayapura": ["Bijapur", "Vijayapura"],
    "vijayanagara": ["Hosapete"],
    "yadgiri": ["Yadgir"],
}

# Equivalent names used in Open-Meteo `admin2` metadata for Karnataka districts.
KARNATAKA_DISTRICT_SYNONYMS: Dict[str, Tuple[str, ...]] = {
    "bagalkot": ("bagalkot", "bagalkote"),
    "bagalkote": ("bagalkot", "bagalkote"),
    "ballari": ("ballari", "bellary"),
    "bellary": ("ballari", "bellary"),
    "belagavi": ("belagavi", "belgaum"),
    "belgaum": ("belagavi", "belgaum"),
    "bengaluru": ("bengaluru", "bengaluru urban", "bangalore"),
    "bengaluru urban": ("bengaluru urban", "bengaluru", "bangalore"),
    "bengaluru rural": ("bengaluru rural", "bangalore rural"),
    "bidar": ("bidar",),
    "chamarajanagar": ("chamarajanagar", "chamrajnagar"),
    "chikkaballapura": ("chikballapur", "chikkaballapur", "chikkaballapura"),
    "chikkaballapur": ("chikballapur", "chikkaballapur", "chikkaballapura"),
    "chikballapur": ("chikballapur", "chikkaballapur", "chikkaballapura"),
    "chikkamagaluru": ("chikkamagaluru", "chikmagalur"),
    "chitradurga": ("chitradurga",),
    "dakshina kannada": ("dakshina kannada", "south kanara"),
    "davanagere": ("davanagere", "davangere"),
    "kalaburagi": ("kalaburagi", "gulbarga"),
    "kodagu": ("kodagu", "coorg"),
    "mysuru": ("mysuru", "mysore"),
    "ramanagara": ("ramanagara", "ramanagaram"),
    "shivamogga": ("shivamogga", "shimoga"),
    "tumakuru": ("tumakuru", "tumkur"),
    "uttara kannada": ("uttara kannada", "kanara north", "north kanara"),
    "vijayapura": ("vijayapura", "bijapur"),
    "vijayanagara": ("vijayanagara", "vijayanagar", "ballari"),
}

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


def _normalize_text(value: Optional[str]) -> str:
    """Normalize diacritics, punctuation, and whitespace for case-insensitive matching."""
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFKD", str(value))
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-z0-9\s]", " ", ascii_only.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _clean_place_part(value: Optional[str]) -> str:
    """Trim whitespace and redundant spaces from a location component."""
    if not value:
        return ""
    return re.sub(r"\s+", " ", str(value).strip(" ,"))


def _district_variants(district: Optional[str]) -> Tuple[str, ...]:
    """Return normalized equivalent names used in Open-Meteo `admin2` metadata."""
    norm = _normalize_text(district)
    if not norm:
        return ()
    norm = re.sub(r"\s+district$", "", norm).strip()
    return KARNATAKA_DISTRICT_SYNONYMS.get(norm, (norm,))


def _generate_spelling_variants(place: str) -> List[str]:
    """Build ordered Open-Meteo candidate names for a Karnataka taluk or district."""
    cleaned = _clean_place_part(place)
    if not cleaned:
        return []

    candidates: List[str] = [cleaned]
    norm = _normalize_text(cleaned)

    for alias in KARNATAKA_PLACE_ALIASES.get(norm, []):
        if alias not in candidates:
            candidates.append(alias)

    # Generate conservative Indian English transliteration variants only as fallbacks.
    generated: List[str] = []
    if re.search(r"(?:^|\s)[tdbgkpc]h", norm):
        deaspirated = re.sub(r"\b([tdbgkpc])h", r"\1", cleaned, flags=re.IGNORECASE)
        deaspirated = re.sub(r"th", "t", deaspirated, flags=re.IGNORECASE)
        generated.append(deaspirated)

    if len(cleaned) > 5 and cleaned[-1].lower() in {"a", "u", "e"}:
        stem = cleaned[:-1]
        generated.append(stem)
        if re.search(r"([bcdfghjklmnpqrstvwxyz])\1", stem, flags=re.IGNORECASE):
            generated.append(re.sub(r"([bcdfghjklmnpqrstvwxyz])\1", r"\1", stem, flags=re.IGNORECASE))

    if re.search(r"([bcdfghjklmnpqrstvwxyz])\1", cleaned, flags=re.IGNORECASE):
        generated.append(re.sub(r"([bcdfghjklmnpqrstvwxyz])\1", r"\1", cleaned, flags=re.IGNORECASE))

    for item in generated:
        item_clean = _clean_place_part(item)
        if len(item_clean) >= 3 and item_clean.lower() not in {c.lower() for c in candidates}:
            candidates.append(item_clean)

    return candidates


def _parse_location_context(
    query: str,
    district: Optional[str] = None,
    taluk: Optional[str] = None,
    state: Optional[str] = None,
) -> Dict[str, Any]:
    """Extract primary place, district, and state context from structured or comma-separated input."""
    cleaned_query = _clean_place_part(query)
    parts = [_clean_place_part(p) for p in cleaned_query.split(",") if _clean_place_part(p)]

    explicit_taluk = _clean_place_part(taluk)
    explicit_district = _clean_place_part(district)
    explicit_state = _clean_place_part(state)

    inferred_state = explicit_state
    work_parts = list(parts)
    if work_parts and _normalize_text(work_parts[-1]) == "india":
        work_parts.pop()
    if work_parts and _normalize_text(work_parts[-1]) in {"karnataka", "ka"}:
        inferred_state = "Karnataka"
        work_parts.pop()

    # Handle structured 3+ part strings like "Ron, Gadag, Karnataka, India" passed as `location`.
    inferred_taluk = explicit_taluk
    inferred_district = explicit_district
    if not inferred_taluk and not inferred_district and len(work_parts) >= 2:
        if inferred_state or len(parts) >= 3:
            inferred_taluk = work_parts[0]
            inferred_district = work_parts[-1]
        else:
            # 2-part free-form query like "Pune, Maharashtra" without India/Karnataka.
            inferred_taluk = work_parts[0]
            inferred_state = work_parts[1]
    elif not inferred_taluk and not inferred_district and len(work_parts) == 1:
        inferred_taluk = work_parts[0]

    target_place = explicit_taluk or inferred_taluk or explicit_district or inferred_district or cleaned_query
    has_state_context = bool(inferred_state) or bool(explicit_district) or bool(explicit_taluk)

    return {
        "cleaned_query": cleaned_query,
        "target_place": target_place,
        "district": inferred_district or None,
        "taluk": inferred_taluk or None,
        "state": inferred_state or None,
        "has_state_context": has_state_context,
    }


def _fetch_open_meteo_search(search_name: str, count: int = 10) -> List[Dict[str, Any]]:
    """Query Open-Meteo's geocoding API for one place string, retrying once on timeout."""
    params = {"name": search_name, "count": count, "language": "en", "format": "json"}
    last_exc: Optional[Exception] = None
    for attempt in range(2):
        try:
            response = httpx.get(OPEN_METEO_GEOCODING_URL, params=params, timeout=8.0)
            response.raise_for_status()
            payload = response.json()
            return list(payload.get("results") or [])
        except httpx.TimeoutException as exc:
            last_exc = exc
            logger.warning("Open-Meteo geocoding timed out for '%s' (attempt %d)", search_name, attempt + 1)
            if attempt == 0:
                continue
        except httpx.HTTPError as exc:
            logger.warning("Open-Meteo geocoding failed: %s", exc.__class__.__name__)
            raise ServiceUnavailableError(
                message="Unable to reach weather geocoding service.",
                code="weather_provider_unavailable",
            ) from exc
        except ValueError as exc:
            logger.warning("Open-Meteo geocoding returned invalid JSON")
            raise ServiceUnavailableError(
                message="Weather geocoding service returned an unreadable response.",
                code="weather_invalid_response",
            ) from exc

    raise ServiceUnavailableError(
        message="Unable to reach weather geocoding service.",
        code="weather_provider_unavailable",
    ) from last_exc


def _score_geocoding_result(
    candidate: Dict[str, Any],
    target_place: str,
    district: Optional[str] = None,
    state: Optional[str] = None,
) -> int:
    """Rank Open-Meteo geocoding candidates so exact Karnataka taluk/district hits win."""
    score = 0
    country_code = str(candidate.get("country_code") or "").upper()
    admin1 = _normalize_text(candidate.get("admin1"))
    admin2 = re.sub(r"\s+district$", "", _normalize_text(candidate.get("admin2"))).strip()
    cand_name = _normalize_text(candidate.get("name"))
    target_norm = _normalize_text(target_place)
    state_norm = _normalize_text(state) or "karnataka"

    if country_code == "IN":
        score += 1000
    if state_norm and state_norm in admin1:
        score += 500
    elif "karnataka" in admin1:
        score += 450

    district_norms = _district_variants(district)
    if district_norms and admin2:
        if any(d == admin2 or d in admin2 or admin2 in d for d in district_norms):
            score += 350

    if target_norm and cand_name:
        target_compact = target_norm.replace(" ", "")
        cand_compact = cand_name.replace(" ", "")
        if cand_name == target_norm or cand_compact == target_compact:
            score += 220
        elif cand_name.startswith(target_norm) or target_norm.startswith(cand_name):
            score += 90

    # Prefer town/village settlements over airports or streets with similar names.
    if any(token in cand_name for token in ("airport", " rd", "road", "station")):
        score -= 180

    pop = float(candidate.get("population") or 0)
    if pop > 0:
        score += min(50, int(pop / 10000))

    return score


def _search_place_candidates(
    place: str,
    district: Optional[str] = None,
    state: Optional[str] = None,
    require_india: bool = False,
) -> Optional[Dict[str, Any]]:
    """Try Open-Meteo search queries across spelling variants for a single place."""
    state_label = _clean_place_part(state)
    variants = _generate_spelling_variants(place)
    tried_queries: set[str] = set()
    best_match: Optional[Dict[str, Any]] = None
    best_score = -10_000

    for idx, variant in enumerate(variants):
        search_strings: List[str] = []
        if state_label:
            search_strings.append(f"{variant}, {state_label}")
            search_strings.append(variant)
        else:
            search_strings.append(variant)

        for search_str in search_strings:
            key = search_str.lower()
            if key in tried_queries:
                continue
            tried_queries.add(key)

            results = _fetch_open_meteo_search(search_str, count=10)
            if not results:
                continue

            filtered = (
                [r for r in results if str(r.get("country_code") or "").upper() == "IN"]
                if require_india
                else results
            )
            if not filtered:
                continue

            for item in filtered:
                if item.get("latitude") is None or item.get("longitude") is None:
                    continue
                score = _score_geocoding_result(item, target_place=place, district=district, state=state_label)
                if score > best_score:
                    best_score = score
                    best_match = item

            # Stop immediately if we have a strong Karnataka/India match on the primary variant.
            if best_match is not None and (not require_india or best_score >= 1400 or idx == 0):
                return best_match

    return best_match


def _build_resolved_payload(
    best: Dict[str, Any],
    resolution_level: str,
    fallback_used: bool = False,
    fallback_district: Optional[str] = None,
) -> Dict[str, Any]:
    """Convert an Open-Meteo geocoding hit into our internal cached dict."""
    parts = [part for part in [best.get("name"), best.get("admin1"), best.get("country")] if part]
    label = ", ".join(parts)
    if fallback_used and fallback_district:
        label = f"{fallback_district}, {best.get('admin1') or 'Karnataka'}, {best.get('country') or 'India'}"
    return {
        "label": label,
        "resolved_name": best.get("name"),
        "admin2": best.get("admin2"),
        "latitude": float(best["latitude"]),
        "longitude": float(best["longitude"]),
        "timezone": best.get("timezone") or "Asia/Kolkata",
        "resolution_level": resolution_level,
        "fallback_used": fallback_used,
    }


def geocode_location(
    query: str,
    district: Optional[str] = None,
    taluk: Optional[str] = None,
    state: Optional[str] = None,
    ttl_seconds: int = 86400,
) -> Dict[str, Any]:
    """Resolve a Karnataka taluk, district, or location string to coordinates via Open-Meteo."""
    cleaned = _clean_place_part(query)
    if len(cleaned) < 2:
        raise AppError("Location query must contain at least 2 characters", status_code=422, code="validation_error")

    ctx = _parse_location_context(cleaned, district=district, taluk=taluk, state=state)
    cache_key = "|".join(
        [
            "geo",
            _normalize_text(ctx["cleaned_query"]),
            _normalize_text(ctx["district"]),
            _normalize_text(ctx["taluk"]),
            _normalize_text(ctx["state"]),
        ]
    )
    cached = weather_cache.get(cache_key)
    if cached is not None:
        return cached

    target_place = ctx["target_place"]
    resolved_district = ctx["district"]
    resolved_state = ctx["state"]
    require_india = bool(
        resolved_district
        or _normalize_text(resolved_state) == "karnataka"
        or "india" in _normalize_text(cleaned)
    )

    # 1. Resolve exact taluk / primary place (with `place, state`, bare `place`, and spelling aliases).
    best = _search_place_candidates(
        place=target_place,
        district=resolved_district,
        state=resolved_state,
        require_india=require_india,
    )

    # Guard against matching an unrelated taluk outside the requested district when a district was given.
    if best is not None and resolved_district and _normalize_text(target_place) != _normalize_text(resolved_district):
        best_admin2 = re.sub(r"\s+district$", "", _normalize_text(best.get("admin2"))).strip()
        district_norms = _district_variants(resolved_district)
        if best_admin2 and district_norms and not any(
            d == best_admin2 or d in best_admin2 or best_admin2 in d for d in district_norms
        ):
            logger.info(
                "Geocoding candidate '%s' (admin2='%s') did not match requested district '%s'; falling back to district",
                best.get("name"),
                best.get("admin2"),
                resolved_district,
            )
            best = None

    if best is not None:
        level = "taluk" if (ctx["taluk"] and resolved_district and _normalize_text(ctx["taluk"]) != _normalize_text(resolved_district)) else (
            "district" if resolved_district else "exact"
        )
        resolved = _build_resolved_payload(best, resolution_level=level, fallback_used=False)
        weather_cache.set(cache_key, resolved, ttl_seconds=ttl_seconds)
        return resolved

    # 2. Fallback to verified Open-Meteo geocoding for the parent district (never invent coordinates).
    if resolved_district and _normalize_text(target_place) != _normalize_text(resolved_district):
        district_best = _search_place_candidates(
            place=resolved_district,
            district=resolved_district,
            state=resolved_state or "Karnataka",
            require_india=True,
        )
        if district_best is not None:
            logger.info(
                "Taluk '%s' could not be resolved directly; using verified district coordinates for '%s'",
                target_place,
                resolved_district,
            )
            resolved = _build_resolved_payload(
                district_best,
                resolution_level="district_fallback",
                fallback_used=True,
                fallback_district=resolved_district,
            )
            weather_cache.set(cache_key, resolved, ttl_seconds=ttl_seconds)
            return resolved

    raise NotFoundError(f"Could not find geographic coordinates for location '{cleaned}'")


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

    payload: Optional[Dict[str, Any]] = None
    last_exc: Optional[Exception] = None
    for attempt in range(2):
        try:
            response = httpx.get(OPEN_METEO_FORECAST_URL, params=params, timeout=12.0)
            response.raise_for_status()
            payload = response.json()
            break
        except httpx.TimeoutException as exc:
            last_exc = exc
            logger.warning("Open-Meteo forecast timed out (attempt %d)", attempt + 1)
            if attempt == 0:
                continue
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

    if payload is None:
        raise ServiceUnavailableError(
            message="Weather provider (Open-Meteo) is temporarily unavailable.",
            code="weather_provider_unavailable",
        ) from last_exc

    if "current" not in payload and "daily" not in payload:
        raise ServiceUnavailableError(
            message="Weather provider response did not contain current or forecast data.",
            code="weather_incomplete_data",
        )

    fetched_at = datetime.now(timezone.utc)
    weather_cache.set(cache_key, (payload, fetched_at), ttl_seconds=ttl_seconds)
    return payload, False, fetched_at

import time
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.core.logging import get_logger
from app.data_engineering.normalizers import normalize_commodity_name
from app.data_engineering.pipeline import validate_and_normalize_market_batch
from app.schemas.market import MarketPriceItem

logger = get_logger(__name__)

DATA_GOV_BASE_URL = "https://api.data.gov.in/resource"
AGMARKNET_PORTAL_URL = "https://agmarknet.gov.in/"
DATA_GOV_PORTAL_URL = "https://data.gov.in/"

# data.gov.in edge/WAF stalls requests bearing python-httpx's default User-Agent
AGMARKNET_REQUEST_HEADERS = {
    "User-Agent": "AGRONEX-Backend/1.0",
    "Accept": "application/json",
}
AGMARKNET_TIMEOUT = httpx.Timeout(connect=5.0, read=15.0, write=5.0, pool=5.0)
_MAX_ATTEMPTS = 2
_TRANSIENT_STATUS_CODES = {502, 503, 504}


class MarketTTLCache:
    """In-memory TTL cache for official Agmarknet/data.gov.in responses."""

    def __init__(self) -> None:
        self._store: Dict[str, Tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, val = entry
        if time.monotonic() >= expires_at:
            self._store.pop(key, None)
            return None
        return val

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        self._store[key] = (time.monotonic() + max(1, ttl_seconds), value)

    def clear(self) -> None:
        self._store.clear()


market_cache = MarketTTLCache()

_STATE_ALIASES: Dict[str, str] = {
    "kerala": "Keralam",
    "keralam": "Keralam",
    "orissa": "Odisha",
    "odisha": "Odisha",
    "pondicherry": "Puducherry",
    "puducherry": "Puducherry",
}

_DISTRICT_ALIAS_GROUPS = (
    {"bengaluru urban", "bengaluru rural", "bengaluru", "bangalore", "bangalore urban", "bangalore rural"},
    {"belagavi", "belgaum"},
    {"kalaburagi", "gulbarga"},
    {"mysuru", "mysore"},
    {"shivamogga", "shimoga"},
    {"tumakuru", "tumkur"},
    {"vijayapura", "bijapur"},
    {"ballari", "bellary"},
    {"chikkamagaluru", "chikmagalur"},
    {"dakshina kannada", "mangalore", "mangaluru"},
    {"uttara kannada", "karwar"},
    {"hubballi", "hubli", "dharwad"},
    {"palakkad", "palakad"},
)
_DISTRICT_ALIASES: Dict[str, set] = {}
for _group in _DISTRICT_ALIAS_GROUPS:
    for _name in _group:
        _DISTRICT_ALIASES[_name] = _group


def _normalize_state_filter(state: Optional[str]) -> Optional[str]:
    if not state or not state.strip():
        return None
    cleaned = " ".join(state.strip().split())
    alias = _STATE_ALIASES.get(cleaned.lower())
    if alias:
        return alias
    if cleaned.islower() or cleaned.isupper():
        return cleaned.title()
    # Normalize irregular casing like "andhra pradesh" or "TAMIL NADU" while preserving Title Case
    words = cleaned.split(" ")
    return " ".join(w.capitalize() if w.islower() or w.isupper() else w for w in words)


def _district_matches(actual_district: str, query_district: Optional[str]) -> bool:
    if not query_district or not query_district.strip():
        return True
    q = " ".join(query_district.strip().lower().split())
    a = " ".join(actual_district.strip().lower().split())
    if q in a or a in q:
        return True
    q_aliases = _DISTRICT_ALIASES.get(q)
    if q_aliases and any(alias in a or a in alias for alias in q_aliases):
        return True
    return False


def _commodity_matches(actual_commodity: str, query_commodity: Optional[str]) -> bool:
    if not query_commodity or not query_commodity.strip():
        return True
    q_raw = query_commodity.strip().lower()
    a_raw = actual_commodity.strip().lower()
    if q_raw in a_raw or a_raw in q_raw:
        return True
    q_norm = (normalize_commodity_name(query_commodity) or "").lower()
    a_norm = (normalize_commodity_name(actual_commodity) or "").lower()
    if q_norm and a_norm and (q_norm == a_norm or q_norm in a_norm or a_norm in q_norm):
        return True
    return False


def _matches_local_filters(
    item: MarketPriceItem,
    district: Optional[str] = None,
    market: Optional[str] = None,
    commodity: Optional[str] = None,
) -> bool:
    if not _district_matches(item.district, district):
        return False
    if market and market.strip() and market.strip().lower() not in item.mandi_name.lower():
        return False
    if not _commodity_matches(item.commodity, commodity):
        return False
    return True


def _request_agmarknet_page(
    url: str,
    params: Dict[str, Any],
) -> Tuple[List[Dict[str, Any]], int]:
    """Execute a single data.gov.in Agmarknet GET request with bounded retry and error mapping."""
    response: Optional[httpx.Response] = None
    last_exc: Optional[Exception] = None
    for attempt in range(_MAX_ATTEMPTS):
        try:
            response = httpx.get(
                url,
                params=params,
                headers=AGMARKNET_REQUEST_HEADERS,
                timeout=AGMARKNET_TIMEOUT,
            )
            status_code = getattr(response, "status_code", 200)
            if status_code in _TRANSIENT_STATUS_CODES and attempt < _MAX_ATTEMPTS - 1:
                logger.warning(
                    "data.gov.in Agmarknet API transient HTTP %s; retrying once",
                    status_code,
                )
                time.sleep(0.5)
                continue
            response.raise_for_status()
            last_exc = None
            break
        except (httpx.TimeoutException, httpx.ConnectError, httpx.RemoteProtocolError) as exc:
            last_exc = exc
            if attempt < _MAX_ATTEMPTS - 1:
                logger.warning(
                    "data.gov.in Agmarknet API transient %s; retrying once",
                    exc.__class__.__name__,
                )
                time.sleep(0.5)
                continue
            logger.warning("data.gov.in Agmarknet API request failed: %s", exc.__class__.__name__)
            raise ServiceUnavailableError(
                message="Official data.gov.in Agmarknet API is temporarily unavailable.",
                code="market_provider_unavailable",
            ) from exc
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            logger.warning("data.gov.in Agmarknet API HTTP %s", status_code)
            if status_code in (401, 403):
                raise ServiceUnavailableError(
                    message="Official data.gov.in API key (MANDI_API_KEY) was rejected by data.gov.in.",
                    code="market_integration_unavailable",
                ) from exc
            if status_code == 429:
                raise ServiceUnavailableError(
                    message="Official data.gov.in Agmarknet API rate limit exceeded. Please try again shortly.",
                    code="market_provider_unavailable",
                ) from exc
            raise ServiceUnavailableError(
                message="Official data.gov.in Agmarknet API is temporarily unavailable.",
                code="market_provider_unavailable",
            ) from exc
        except httpx.HTTPError as exc:
            logger.warning("data.gov.in Agmarknet API request failed: %s", exc.__class__.__name__)
            raise ServiceUnavailableError(
                message="Official data.gov.in Agmarknet API is temporarily unavailable.",
                code="market_provider_unavailable",
            ) from exc

    if response is None:
        raise ServiceUnavailableError(
            message="Official data.gov.in Agmarknet API is temporarily unavailable.",
            code="market_provider_unavailable",
        ) from last_exc

    try:
        payload = response.json()
    except ValueError as exc:
        logger.warning("data.gov.in Agmarknet API returned non-JSON payload")
        raise ServiceUnavailableError(
            message="Official data.gov.in Agmarknet API returned an unreadable response.",
            code="market_invalid_response",
        ) from exc

    if not isinstance(payload, dict):
        raise ServiceUnavailableError(
            message="Official data.gov.in Agmarknet API returned an unexpected payload format.",
            code="market_invalid_response",
        )

    if payload.get("status") == "error" or (payload.get("error") and "records" not in payload):
        logger.warning("data.gov.in Agmarknet API returned an upstream error payload")
        raise ServiceUnavailableError(
            message="Official data.gov.in Agmarknet API reported an upstream error.",
            code="market_provider_unavailable",
        )

    records = payload.get("records")
    if not isinstance(records, list):
        raise ServiceUnavailableError(
            message="Official data.gov.in Agmarknet API response missing 'records' array.",
            code="market_incomplete_data",
        )

    raw_total = payload.get("total")
    try:
        total_available = int(raw_total) if raw_total is not None else len(records)
    except (TypeError, ValueError):
        total_available = len(records)
    return records, total_available


def _fetch_paginated_agmarknet_records(
    url: str,
    base_params: Dict[str, Any],
    target_limit: int,
    start_offset: int,
    max_pages: int = 3,
) -> List[Dict[str, Any]]:
    collected: List[Dict[str, Any]] = []
    offset = max(0, start_offset)
    remaining = max(1, target_limit)

    for _ in range(max_pages):
        page_limit = min(100, remaining)
        page_params = {**base_params, "offset": offset, "limit": page_limit}
        page_records, total_available = _request_agmarknet_page(url, page_params)
        if not page_records:
            break
        collected.extend(page_records)
        offset += len(page_records)
        remaining = max(0, target_limit - len(collected))
        if remaining <= 0 or offset >= total_available or len(page_records) < page_limit:
            break

    return collected


def fetch_agmarknet_prices(
    settings: Settings,
    commodity: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    market: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    bypass_cache: bool = False,
) -> Tuple[List[MarketPriceItem], bool, datetime]:
    """Fetch official Agmarknet daily prices from data.gov.in using backend-only MANDI_API_KEY."""
    if not settings.MANDI_API_KEY:
        raise ServiceUnavailableError(
            message="Official data.gov.in API key (MANDI_API_KEY) is not configured.",
            code="market_integration_unavailable",
        )

    normalized_state = _normalize_state_filter(state)
    cache_key = (
        f"agmarknet:{(normalized_state or '').lower()}:{(district or '').strip().lower()}:"
        f"{(market or '').strip().lower()}:{(commodity or '').strip().lower()}:{offset}:{limit}"
    )
    if not bypass_cache:
        cached = market_cache.get(cache_key)
        if cached is not None:
            items, fetched_at = cached
            return items, True, fetched_at

    base_params: Dict[str, Any] = {
        "api-key": settings.MANDI_API_KEY,
        "format": "json",
    }
    if normalized_state:
        base_params["filters[state.keyword]"] = normalized_state

    filtered_params = dict(base_params)
    if district and district.strip():
        filtered_params["filters[district]"] = district.strip()
    if market and market.strip():
        filtered_params["filters[market]"] = market.strip()
    if commodity and commodity.strip():
        filtered_params["filters[commodity]"] = commodity.strip()

    url = f"{DATA_GOV_BASE_URL}/{settings.DATA_GOV_AGMARKNET_RESOURCE_ID}"
    has_subfilters = any(
        k in filtered_params for k in ("filters[district]", "filters[market]", "filters[commodity]")
    )

    records = _fetch_paginated_agmarknet_records(
        url=url,
        base_params=filtered_params,
        target_limit=max(1, limit),
        start_offset=offset,
    )

    used_broadened_search = False
    if not records and has_subfilters:
        # Subfilters can return 0 due to Agmarknet alias differences (e.g. Cashew vs Cashewnuts, Bellary vs Ballari).
        # Broaden cleanly to the state/unfiltered dataset and apply alias-aware local matching.
        records = _fetch_paginated_agmarknet_records(
            url=url,
            base_params=base_params,
            target_limit=200,
            start_offset=0,
            max_pages=2,
        )
        used_broadened_search = True

    fetched_at = datetime.now(timezone.utc)
    normalized_records, report = validate_and_normalize_market_batch(
        records,
        source_name="Agmarknet (data.gov.in)",
        source_url=url,
        is_demo_data=False,
        fetched_at=fetched_at,
    )
    logger.info(
        "Agmarknet ingestion: received=%d valid=%d rejected=%d deduped=%d broadened=%s",
        report.records_received,
        report.records_valid,
        report.records_rejected,
        report.duplicates_removed,
        used_broadened_search,
    )

    items = [
        MarketPriceItem(
            state=rec.state,
            district=rec.district,
            mandi_name=rec.mandi_name,
            commodity=rec.commodity,
            variety=rec.variety,
            grade=rec.grade,
            unit=rec.unit,
            min_price_inr=rec.min_price_inr,
            max_price_inr=rec.max_price_inr,
            modal_price_inr=rec.modal_price_inr,
            arrival_tonnes=rec.arrival_tonnes,
            price_date=rec.price_date,
            source=rec.source,
            is_historical=rec.is_historical,
            is_demo_data=False,
        )
        for rec in normalized_records
    ]

    if used_broadened_search:
        items = [
            item
            for item in items
            if _matches_local_filters(
                item,
                district=district,
                market=market,
                commodity=commodity,
            )
        ][offset : offset + max(1, limit)]

    market_cache.set(cache_key, (items, fetched_at), ttl_seconds=settings.MARKET_CACHE_TTL_SECONDS)
    return items, False, fetched_at


def get_demo_market_records() -> List[MarketPriceItem]:
    """Clearly labelled demonstration market dataset for Karnataka priority commodities.

    Used ONLY when official integration is unconfigured and demonstration mode is explicitly enabled.
    """
    ref_day = date.today() - timedelta(days=1)
    rows = [
        ("Karnataka", "Shivamogga", "Shivamogga APMC", "Arecanut", "Red Variety (Rashi)", "FAQ", "38500", "46200", "43100", "42.5", 0),
        ("Karnataka", "Uttara Kannada", "Sirsi APMC", "Arecanut", "Chali (White)", "FAQ", "34200", "39800", "37600", None, 0),
        ("Karnataka", "Dakshina Kannada", "Puttur APMC", "Arecanut", "New Supari", "FAQ", "33000", "38400", "36200", "18.0", 0),
        ("Karnataka", "Mandya", "Mandya APMC", "Paddy", "Samba Mahsuri (BPT-5204)", "FAQ", "2250", "2540", "2410", "115.0", 0),
        ("Karnataka", "Raichur", "Raichur APMC", "Paddy", "Sona Masuri", "Fine", "2320", "2680", "2520", "240.0", 0),
        ("Karnataka", "Tumakuru", "Tiptur APMC", "Coconut", "Ball Copra / Dry", "FAQ", "11800", "13400", "12650", "31.0", 0),
        ("Karnataka", "Hassan", "Arsikere APMC", "Coconut", "Milling Copra", "FAQ", "10900", "12200", "11550", None, 0),
        ("Karnataka", "Bengaluru Urban", "Yeshwanthpur APMC", "Banana", "Yelakki (Elakki Bale)", "Grade-A", "3800", "5200", "4500", "28.4", 0),
        ("Karnataka", "Mysuru", "Mysuru APMC", "Banana", "Grand Naine (G9)", "FAQ", "1450", "1950", "1720", "54.0", 0),
        ("Karnataka", "Dakshina Kannada", "Mangaluru APMC", "Cashew", "Raw Cashew Nut", "FAQ", "10500", "12800", "11600", None, 0),
        ("Karnataka", "Kodagu", "Madikeri APMC", "Black pepper", "Garbled / Ungarbled", "FAQ", "56500", "62400", "59800", "6.2", 0),
        ("Karnataka", "Chikkamagaluru", "Chikkamagaluru APMC", "Black pepper", "Local", "FAQ", "55000", "60800", "58100", None, 0),
        # Historical trend points (strictly flagged is_historical=True)
        ("Karnataka", "Shivamogga", "Shivamogga APMC", "Arecanut", "Red Variety (Rashi)", "FAQ", "37900", "45400", "42200", "38.0", 7),
        ("Karnataka", "Shivamogga", "Shivamogga APMC", "Arecanut", "Red Variety (Rashi)", "FAQ", "37200", "44900", "41600", "40.0", 14),
        ("Karnataka", "Mandya", "Mandya APMC", "Paddy", "Samba Mahsuri (BPT-5204)", "FAQ", "2210", "2490", "2360", "98.0", 7),
        ("Karnataka", "Mandya", "Mandya APMC", "Paddy", "Samba Mahsuri (BPT-5204)", "FAQ", "2180", "2460", "2320", "90.0", 14),
        ("Karnataka", "Tumakuru", "Tiptur APMC", "Coconut", "Ball Copra / Dry", "FAQ", "11500", "13100", "12350", "29.0", 7),
        ("Karnataka", "Tumakuru", "Tiptur APMC", "Coconut", "Ball Copra / Dry", "FAQ", "11200", "12850", "12100", "27.0", 14),
        ("Karnataka", "Bengaluru Urban", "Yeshwanthpur APMC", "Banana", "Yelakki (Elakki Bale)", "Grade-A", "3600", "4950", "4300", "25.0", 7),
        ("Karnataka", "Dakshina Kannada", "Mangaluru APMC", "Cashew", "Raw Cashew Nut", "FAQ", "10200", "12400", "11300", None, 7),
        ("Karnataka", "Kodagu", "Madikeri APMC", "Black pepper", "Garbled / Ungarbled", "FAQ", "55800", "61500", "58900", "5.5", 7),
    ]

    result: List[MarketPriceItem] = []
    for state, district, mandi, comm, variety, grade, pmin, pmax, pmod, arr, days_ago in rows:
        pdate = ref_day - timedelta(days=days_ago)
        result.append(
            MarketPriceItem(
                state=state,
                district=district,
                mandi_name=mandi,
                commodity=comm,
                variety=variety,
                grade=grade,
                unit="Quintal",
                min_price_inr=Decimal(pmin),
                max_price_inr=Decimal(pmax),
                modal_price_inr=Decimal(pmod),
                arrival_tonnes=Decimal(arr) if arr is not None else None,
                price_date=pdate,
                source="AGRONEX Demonstration Sample (Not Live Agmarknet)",
                is_historical=True,
                is_demo_data=True,
            )
        )
    return result

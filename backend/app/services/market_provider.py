import time
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.core.logging import get_logger
from app.data_engineering.pipeline import validate_and_normalize_market_batch
from app.schemas.market import MarketPriceItem

logger = get_logger(__name__)

DATA_GOV_BASE_URL = "https://api.data.gov.in/resource"
AGMARKNET_PORTAL_URL = "https://agmarknet.gov.in/"
DATA_GOV_PORTAL_URL = "https://data.gov.in/"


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

    cache_key = (
        f"agmarknet:{(state or '').lower()}:{(district or '').lower()}:"
        f"{(market or '').lower()}:{(commodity or '').lower()}:{offset}:{limit}"
    )
    if not bypass_cache:
        cached = market_cache.get(cache_key)
        if cached is not None:
            items, fetched_at = cached
            return items, True, fetched_at

    params: Dict[str, Any] = {
        "api-key": settings.MANDI_API_KEY,
        "format": "json",
        "offset": offset,
        "limit": min(100, max(1, limit)),
    }
    if state and state.strip():
        params["filters[state]"] = state.strip()
    if district and district.strip():
        params["filters[district]"] = district.strip()
    if market and market.strip():
        params["filters[market]"] = market.strip()
    if commodity and commodity.strip():
        params["filters[commodity]"] = commodity.strip()

    url = f"{DATA_GOV_BASE_URL}/{settings.DATA_GOV_AGMARKNET_RESOURCE_ID}"

    try:
        response = httpx.get(url, params=params, timeout=12.0)
        response.raise_for_status()
        payload = response.json()
    except httpx.HTTPError as exc:
        logger.warning("data.gov.in Agmarknet API request failed: %s", exc.__class__.__name__)
        raise ServiceUnavailableError(
            message="Official data.gov.in Agmarknet API is temporarily unavailable.",
            code="market_provider_unavailable",
        ) from exc
    except ValueError as exc:
        logger.warning("data.gov.in Agmarknet API returned non-JSON payload")
        raise ServiceUnavailableError(
            message="Official data.gov.in Agmarknet API returned an unreadable response.",
            code="market_invalid_response",
        ) from exc

    records = payload.get("records")
    if not isinstance(records, list):
        raise ServiceUnavailableError(
            message="Official data.gov.in Agmarknet API response missing 'records' array.",
            code="market_incomplete_data",
        )

    fetched_at = datetime.now(timezone.utc)
    normalized_records, report = validate_and_normalize_market_batch(
        records,
        source_name="Agmarknet (data.gov.in)",
        source_url=url,
        is_demo_data=False,
        fetched_at=fetched_at,
    )
    logger.info(
        "Agmarknet ingestion: received=%d valid=%d rejected=%d deduped=%d",
        report.records_received,
        report.records_valid,
        report.records_rejected,
        report.duplicates_removed,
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

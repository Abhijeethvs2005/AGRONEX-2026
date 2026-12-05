import math
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Dict, Optional

MISSING_TEXT_SENTINELS = {
    "",
    "na",
    "n/a",
    "null",
    "none",
    "nan",
    "nr",
    "nil",
    "-",
    "--",
    "---",
    "unavailable",
    "not available",
    "missing",
}

MISSING_NUMERIC_SENTINELS = {Decimal("-999"), Decimal("-999.0"), Decimal("-999.00"), Decimal("-9999")}

CANONICAL_COMMODITIES: Dict[str, str] = {
    "arecanut": "Arecanut",
    "areca nut": "Arecanut",
    "areca nut betelnut": "Arecanut",
    "betelnut": "Arecanut",
    "supari": "Arecanut",
    "adike": "Arecanut",
    "areca catechu": "Arecanut",
    "paddy": "Paddy",
    "paddy dhan": "Paddy",
    "paddy common": "Paddy",
    "dhan": "Paddy",
    "rice paddy": "Paddy",
    "rice": "Rice",
    "bhatta": "Paddy",
    "coconut": "Coconut",
    "nariyal": "Coconut",
    "thengu": "Coconut",
    "copra": "Coconut",
    "ball copra": "Coconut",
    "milling copra": "Coconut",
    "tender coconut": "Coconut",
    "banana": "Banana",
    "kela": "Banana",
    "bale": "Banana",
    "elakki bale": "Banana",
    "yelakki banana": "Banana",
    "cashew": "Cashew",
    "cashewnut": "Cashew",
    "cashewnuts": "Cashew",
    "cashew nut": "Cashew",
    "cashew nuts": "Cashew",
    "raw cashewnut": "Cashew",
    "raw cashew nut": "Cashew",
    "kaju": "Cashew",
    "geru": "Cashew",
    "black pepper": "Black pepper",
    "pepper": "Black pepper",
    "pepper garbled": "Black pepper",
    "pepper ungarbled": "Black pepper",
    "kali mirch": "Black pepper",
    "kari menasu": "Black pepper",
    "ragi": "Ragi (Finger Millet)",
    "finger millet": "Ragi (Finger Millet)",
    "maize": "Maize",
    "corn": "Maize",
    "tomato": "Tomato",
    "potato": "Potato",
    "onion": "Onion",
}

CANONICAL_CROPS: Dict[str, str] = {
    **CANONICAL_COMMODITIES,
    "oryza sativa": "Paddy",
    "cocos nucifera": "Coconut",
    "musa": "Banana",
    "anacardium occidentale": "Cashew",
    "piper nigrum": "Black pepper",
    "eleusine coracana": "Ragi (Finger Millet)",
    "zea mays": "Maize",
    "general": "General",
    "all crops": "General",
}


def _clean_key(raw: str) -> str:
    cleaned = re.sub(r"[/(),._-]+", " ", raw.strip().lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_commodity_name(raw: Optional[str]) -> Optional[str]:
    """Normalize commodity aliases (e.g. 'Areca Nut (Supari)', 'Paddy(Dhan)') into canonical names."""
    if not raw or not isinstance(raw, str):
        return None
    stripped = re.sub(r"\s+", " ", raw.strip())
    if _clean_key(stripped) in MISSING_TEXT_SENTINELS:
        return None

    key = _clean_key(stripped)
    if key in CANONICAL_COMMODITIES:
        return CANONICAL_COMMODITIES[key]

    # Prefix / token fallback for Agmarknet strings like 'Paddy(Dhan)(Common)' or 'Black Pepper - Garbled'
    for alias, canonical in CANONICAL_COMMODITIES.items():
        if re.search(rf"\b{re.escape(alias)}\b", key):
            return canonical

    return stripped.title()


def normalize_crop_name(raw: Optional[str]) -> Optional[str]:
    """Normalize crop names across English, Kannada transliterations, and botanical names."""
    if not raw or not isinstance(raw, str):
        return None
    stripped = re.sub(r"\s+", " ", raw.strip())
    if _clean_key(stripped) in MISSING_TEXT_SENTINELS:
        return None

    key = _clean_key(stripped)
    if key in CANONICAL_CROPS:
        return CANONICAL_CROPS[key]

    for alias, canonical in CANONICAL_CROPS.items():
        if re.search(rf"\b{re.escape(alias)}\b", key):
            return canonical

    return stripped.title()


def parse_optional_number(raw: Any) -> Optional[Decimal]:
    """Parse numeric input strictly, preserving missing or sentinel values as None (never 0)."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, float) and (math.isnan(raw) or math.isinf(raw)):
        return None

    text_val = str(raw).strip().replace(",", "")
    if text_val.lower() in MISSING_TEXT_SENTINELS:
        return None

    try:
        dec = Decimal(text_val)
    except (InvalidOperation, ValueError):
        return None

    if dec in MISSING_NUMERIC_SENTINELS or not dec.is_finite():
        return None
    return dec


def parse_flexible_date(raw: Any) -> Optional[date]:
    """Parse ISO or Indian DD/MM/YYYY date strings cleanly."""
    if isinstance(raw, date) and not isinstance(raw, datetime):
        return raw
    if isinstance(raw, datetime):
        return raw.date()
    if not raw:
        return None

    text_val = str(raw).strip()
    if _clean_key(text_val) in MISSING_TEXT_SENTINELS:
        return None

    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y%m%d", "%d %b %Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(text_val, fmt).date()
        except ValueError:
            continue
    return None


def standardize_price_to_quintal(amount: Any, unit: Optional[str] = "Quintal") -> Optional[Decimal]:
    """Convert price amounts from Kg, Quintal (100 Kg), or Tonne/MT into INR per Quintal."""
    val = parse_optional_number(amount)
    if val is None or val < 0:
        return None

    unit_key = _clean_key(unit or "quintal")
    if unit_key in {"quintal", "qtl", "rs quintal", "inr quintal", "per quintal", "100kg", "100 kg"}:
        factor = Decimal("1")
    elif unit_key in {"kg", "kilogram", "rs kg", "inr kg", "per kg"}:
        factor = Decimal("100")
    elif unit_key in {"tonne", "tonnes", "ton", "tons", "mt", "metric ton", "metric tonne"}:
        factor = Decimal("0.1")
    else:
        return None

    return (val * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def standardize_weight_to_tonnes(amount: Any, unit: Optional[str] = "Tonnes") -> Optional[Decimal]:
    """Convert weight/arrival quantities from Kg, Quintal, or Tonne/MT into Tonnes."""
    val = parse_optional_number(amount)
    if val is None or val < 0:
        return None

    unit_key = _clean_key(unit or "tonnes")
    if unit_key in {"tonne", "tonnes", "ton", "tons", "mt", "metric ton", "metric tonne"}:
        factor = Decimal("1")
    elif unit_key in {"quintal", "quintals", "qtl"}:
        factor = Decimal("0.1")
    elif unit_key in {"kg", "kgs", "kilogram", "kilograms"}:
        factor = Decimal("0.001")
    else:
        return None

    return (val * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def standardize_area_to_acres(amount: Any, unit: Optional[str] = "acres") -> Optional[Decimal]:
    """Convert parcel area from acres, hectares, guntas, or cents into Acres."""
    val = parse_optional_number(amount)
    if val is None or val <= 0:
        return None

    unit_key = _clean_key(unit or "acres")
    factors = {
        "acre": Decimal("1"),
        "acres": Decimal("1"),
        "hectare": Decimal("2.47105"),
        "hectares": Decimal("2.47105"),
        "ha": Decimal("2.47105"),
        "gunta": Decimal("0.025"),
        "guntas": Decimal("0.025"),
        "cent": Decimal("0.01"),
        "cents": Decimal("0.01"),
    }
    factor = factors.get(unit_key)
    if factor is None:
        return None
    return (val * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def standardize_wind_to_kph(speed: Any, unit: Optional[str] = "m/s") -> Optional[Decimal]:
    """Convert wind speed from m/s, knots, or km/h into standardized km/h."""
    val = parse_optional_number(speed)
    if val is None or val < 0:
        return None

    unit_key = _clean_key(unit or "m/s")
    if unit_key in {"km h", "kmph", "kph", "km hr"}:
        factor = Decimal("1")
    elif unit_key in {"m s", "mps", "m sec"}:
        factor = Decimal("3.6")
    elif unit_key in {"kt", "kts", "knot", "knots"}:
        factor = Decimal("1.852")
    else:
        return None
    return (val * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

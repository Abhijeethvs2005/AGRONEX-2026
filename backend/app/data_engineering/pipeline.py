from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.market import MarketPriceRecord
from app.data_engineering.normalizers import (
    normalize_commodity_name,
    parse_flexible_date,
    parse_optional_number,
    standardize_price_to_quintal,
    standardize_weight_to_tonnes,
    standardize_wind_to_kph,
)


@dataclass
class NormalizedMarketRecord:
    """Validated, unit-standardized market record carrying explicit source provenance."""

    state: str
    district: str
    mandi_name: str
    commodity: str
    variety: str
    grade: Optional[str]
    unit: str
    min_price_inr: Decimal
    max_price_inr: Decimal
    modal_price_inr: Decimal
    arrival_tonnes: Optional[Decimal]
    price_date: date
    source: str
    source_url: Optional[str]
    fetched_at: datetime
    raw_commodity: str
    raw_price_unit: str
    is_historical: bool
    is_demo_data: bool = False

    def dedupe_key(self) -> Tuple[str, str, str, str, str, date]:
        return (
            self.state.lower(),
            self.district.lower(),
            self.mandi_name.lower(),
            self.commodity.lower(),
            self.variety.lower(),
            self.price_date,
        )


@dataclass
class IngestionReport:
    """Auditable summary of an ingestion run for validation, deduplication, and persistence."""

    source_name: str
    source_url: Optional[str]
    records_received: int = 0
    records_valid: int = 0
    records_rejected: int = 0
    duplicates_removed: int = 0
    records_inserted: int = 0
    records_updated: int = 0
    rejection_reasons: List[str] = field(default_factory=list)
    ingested_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class NasaPowerDailyObservation:
    """Normalized daily NASA POWER agroclimatology observation preserving missing nulls."""

    observation_date: date
    latitude: float
    longitude: float
    temp_max_c: Optional[float]
    temp_min_c: Optional[float]
    precipitation_mm: Optional[float]
    humidity_pct: Optional[float]
    wind_speed_kph: Optional[float]
    solar_irradiance_kwh_m2: Optional[float]
    source: str
    source_url: str
    fetched_at: datetime


def _completeness_score(rec: NormalizedMarketRecord) -> int:
    score = 0
    if rec.arrival_tonnes is not None:
        score += 2
    if rec.grade:
        score += 1
    if rec.variety and rec.variety != "FAQ":
        score += 1
    return score


def validate_and_normalize_market_batch(
    raw_records: Sequence[Dict[str, Any]],
    source_name: str = "Agmarknet (data.gov.in)",
    source_url: Optional[str] = "https://api.data.gov.in/",
    is_demo_data: bool = False,
    fetched_at: Optional[datetime] = None,
) -> Tuple[List[NormalizedMarketRecord], IngestionReport]:
    """Validate, normalize commodity names & units, track provenance, and deduplicate a batch."""
    now_utc = fetched_at or datetime.now(timezone.utc)
    today = date.today()
    report = IngestionReport(
        source_name=source_name,
        source_url=source_url,
        records_received=len(raw_records),
        ingested_at=now_utc,
    )

    deduped: Dict[Tuple[str, str, str, str, str, date], NormalizedMarketRecord] = {}

    for idx, rec in enumerate(raw_records):
        if not isinstance(rec, dict):
            report.records_rejected += 1
            report.rejection_reasons.append(f"Row {idx}: non-object payload")
            continue

        raw_commodity = str(rec.get("commodity") or "").strip()
        commodity = normalize_commodity_name(raw_commodity)
        if not commodity:
            report.records_rejected += 1
            report.rejection_reasons.append(f"Row {idx}: missing or invalid commodity")
            continue

        state = str(rec.get("state") or "").strip()
        district = str(rec.get("district") or "").strip()
        mandi = str(rec.get("market") or rec.get("mandi_name") or "").strip()
        if not state or not district or not mandi:
            report.records_rejected += 1
            report.rejection_reasons.append(f"Row {idx}: missing state/district/mandi")
            continue

        price_date = parse_flexible_date(rec.get("arrival_date") or rec.get("price_date"))
        if price_date is None:
            report.records_rejected += 1
            report.rejection_reasons.append(f"Row {idx}: invalid or missing reporting date")
            continue

        raw_price_unit = str(rec.get("price_unit") or rec.get("unit") or "Quintal").strip()
        min_p = standardize_price_to_quintal(rec.get("min_price") if "min_price" in rec else rec.get("min_price_inr"), raw_price_unit)
        max_p = standardize_price_to_quintal(rec.get("max_price") if "max_price" in rec else rec.get("max_price_inr"), raw_price_unit)
        modal_p = standardize_price_to_quintal(rec.get("modal_price") if "modal_price" in rec else rec.get("modal_price_inr"), raw_price_unit)

        if min_p is None or max_p is None or modal_p is None:
            report.records_rejected += 1
            report.rejection_reasons.append(f"Row {idx}: missing or invalid price/unit ({raw_price_unit})")
            continue
        if max_p < min_p:
            report.records_rejected += 1
            report.rejection_reasons.append(f"Row {idx}: max_price ({max_p}) < min_price ({min_p})")
            continue

        raw_arr_unit = str(rec.get("arrival_unit") or "Tonnes").strip()
        raw_arr = (
            rec.get("arrivals_in_tonnes")
            if "arrivals_in_tonnes" in rec
            else rec.get("arrival_tonnes")
        )
        arrivals = standardize_weight_to_tonnes(raw_arr, raw_arr_unit)

        variety = str(rec.get("variety") or "FAQ").strip() or "FAQ"
        grade_raw = str(rec.get("grade")).strip() if rec.get("grade") else None
        grade = grade_raw if grade_raw else None

        normalized = NormalizedMarketRecord(
            state=state,
            district=district,
            mandi_name=mandi,
            commodity=commodity,
            variety=variety,
            grade=grade,
            unit="Quintal",
            min_price_inr=min_p,
            max_price_inr=max_p,
            modal_price_inr=modal_p,
            arrival_tonnes=arrivals,
            price_date=price_date,
            source=source_name,
            source_url=source_url,
            fetched_at=now_utc,
            raw_commodity=raw_commodity,
            raw_price_unit=raw_price_unit,
            is_historical=price_date < today,
            is_demo_data=bool(is_demo_data or rec.get("is_demo_data")),
        )

        key = normalized.dedupe_key()
        if key in deduped:
            report.duplicates_removed += 1
            if _completeness_score(normalized) > _completeness_score(deduped[key]):
                deduped[key] = normalized
        else:
            deduped[key] = normalized

    valid_records = list(deduped.values())
    report.records_valid = len(valid_records)
    return valid_records, report


def ingest_market_records_to_db(
    db: Session,
    records: Sequence[NormalizedMarketRecord],
    source_name: str = "Agmarknet (data.gov.in)",
    source_url: Optional[str] = "https://api.data.gov.in/",
) -> IngestionReport:
    """Upsert real, validated market records into PostgreSQL/SQLite. Rejects demonstration records."""
    report = IngestionReport(
        source_name=source_name,
        source_url=source_url,
        records_received=len(records),
    )

    seen_keys: Dict[Tuple[str, str, str, str, str, date], NormalizedMarketRecord] = {}
    for rec in records:
        if rec.is_demo_data:
            report.records_rejected += 1
            report.rejection_reasons.append(
                f"Rejected demo record ({rec.commodity} @ {rec.mandi_name}): demonstration data cannot be stored as real observations."
            )
            continue

        key = rec.dedupe_key()
        if key in seen_keys:
            report.duplicates_removed += 1
            if _completeness_score(rec) > _completeness_score(seen_keys[key]):
                seen_keys[key] = rec
        else:
            seen_keys[key] = rec

    for rec in seen_keys.values():
        existing = db.scalar(
            select(MarketPriceRecord).where(
                MarketPriceRecord.state == rec.state,
                MarketPriceRecord.district == rec.district,
                MarketPriceRecord.mandi_name == rec.mandi_name,
                MarketPriceRecord.commodity == rec.commodity,
                MarketPriceRecord.variety == rec.variety,
                MarketPriceRecord.price_date == rec.price_date,
            )
        )
        if existing is None:
            db.add(
                MarketPriceRecord(
                    state=rec.state,
                    district=rec.district,
                    mandi_name=rec.mandi_name,
                    commodity=rec.commodity,
                    variety=rec.variety,
                    unit=rec.unit,
                    min_price_inr=rec.min_price_inr,
                    max_price_inr=rec.max_price_inr,
                    modal_price_inr=rec.modal_price_inr,
                    arrival_tonnes=rec.arrival_tonnes,
                    price_date=rec.price_date,
                    source=rec.source,
                )
            )
            report.records_inserted += 1
        else:
            existing.unit = rec.unit
            existing.min_price_inr = rec.min_price_inr
            existing.max_price_inr = rec.max_price_inr
            existing.modal_price_inr = rec.modal_price_inr
            existing.arrival_tonnes = rec.arrival_tonnes
            existing.source = rec.source
            report.records_updated += 1

    report.records_valid = len(seen_keys)
    db.commit()
    return report


def parse_nasa_power_daily(
    payload: Dict[str, Any],
    fetched_at: Optional[datetime] = None,
) -> List[NasaPowerDailyObservation]:
    """Normalize NASA POWER daily agroclimatology JSON, converting -999 sentinels to None (never 0)."""
    props = payload.get("properties") or {}
    params = props.get("parameter") or {}
    geom = payload.get("geometry") or {}
    coords = geom.get("coordinates") or [0.0, 0.0]
    lon = float(coords[0]) if len(coords) >= 1 else 0.0
    lat = float(coords[1]) if len(coords) >= 2 else 0.0

    # Collect sorted YYYYMMDD keys from any available parameter dict
    date_keys = set()
    for series in params.values():
        if isinstance(series, dict):
            date_keys.update(series.keys())

    now_utc = fetched_at or datetime.now(timezone.utc)
    source_url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    observations: List[NasaPowerDailyObservation] = []

    def _opt_float(param_name: str, day_key: str) -> Optional[float]:
        series = params.get(param_name) or {}
        dec = parse_optional_number(series.get(day_key))
        return float(dec) if dec is not None else None

    for day_key in sorted(date_keys):
        obs_date = parse_flexible_date(day_key)
        if obs_date is None:
            continue

        ws_raw = (params.get("WS2M") or {}).get(day_key)
        ws_kph_dec = standardize_wind_to_kph(ws_raw, "m/s")
        precip_raw = (params.get("PRECTOTCORR") or params.get("PRECTOT") or {}).get(day_key)
        precip_dec = parse_optional_number(precip_raw)

        observations.append(
            NasaPowerDailyObservation(
                observation_date=obs_date,
                latitude=lat,
                longitude=lon,
                temp_max_c=_opt_float("T2M_MAX", day_key),
                temp_min_c=_opt_float("T2M_MIN", day_key),
                precipitation_mm=float(precip_dec) if precip_dec is not None else None,
                humidity_pct=_opt_float("RH2M", day_key),
                wind_speed_kph=float(ws_kph_dec) if ws_kph_dec is not None else None,
                solar_irradiance_kwh_m2=_opt_float("ALLSKY_SFC_SW_DWN", day_key),
                source="NASA POWER Agroclimatology (CC0 / Public Domain)",
                source_url=source_url,
                fetched_at=now_utc,
            )
        )

    return observations

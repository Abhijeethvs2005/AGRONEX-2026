from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.market import MarketPriceRecord
from app.schemas.market import (
    MarketCompareRequest,
    MarketCompareResponse,
    MarketComparisonRow,
    MarketHistoryPoint,
    MarketHistoryResponse,
    MarketPriceItem,
    MarketPricesResponse,
)
from app.services.market_provider import (
    AGMARKNET_PORTAL_URL,
    DATA_GOV_PORTAL_URL,
    fetch_agmarknet_prices,
    get_demo_market_records,
)


def _matches_filter(item: MarketPriceItem, commodity: Optional[str], state: Optional[str], district: Optional[str], market: Optional[str]) -> bool:
    if commodity and commodity.strip() and commodity.strip().lower() not in item.commodity.lower():
        return False
    if state and state.strip() and state.strip().lower() != item.state.lower():
        return False
    if district and district.strip() and district.strip().lower() not in item.district.lower():
        return False
    if market and market.strip() and market.strip().lower() not in item.mandi_name.lower():
        return False
    return True


def _query_db_market_records(
    db: Session,
    commodity: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    market: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    limit: int = 100,
    offset: int = 0,
) -> List[MarketPriceItem]:
    stmt = select(MarketPriceRecord)
    if commodity and commodity.strip():
        stmt = stmt.where(MarketPriceRecord.commodity.ilike(f"%{commodity.strip()}%"))
    if state and state.strip():
        stmt = stmt.where(MarketPriceRecord.state.ilike(state.strip()))
    if district and district.strip():
        stmt = stmt.where(MarketPriceRecord.district.ilike(f"%{district.strip()}%"))
    if market and market.strip():
        stmt = stmt.where(MarketPriceRecord.mandi_name.ilike(f"%{market.strip()}%"))
    if date_from:
        stmt = stmt.where(MarketPriceRecord.price_date >= date_from)
    if date_to:
        stmt = stmt.where(MarketPriceRecord.price_date <= date_to)

    stmt = stmt.order_by(MarketPriceRecord.price_date.desc()).offset(offset).limit(limit)
    rows = list(db.scalars(stmt).all())
    today = date.today()
    return [
        MarketPriceItem(
            id=str(r.id),
            state=r.state,
            district=r.district,
            mandi_name=r.mandi_name,
            commodity=r.commodity,
            variety=r.variety,
            unit=r.unit,
            min_price_inr=r.min_price_inr,
            max_price_inr=r.max_price_inr,
            modal_price_inr=r.modal_price_inr,
            arrival_tonnes=r.arrival_tonnes,
            price_date=r.price_date,
            source=r.source,
            is_historical=r.price_date < today,
            is_demo_data=False,
        )
        for r in rows
    ]


def get_market_prices(
    db: Session,
    settings: Settings,
    commodity: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    market: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    allow_demo: bool = False,
    refresh: bool = False,
    offset: int = 0,
    limit: int = 50,
) -> MarketPricesResponse:
    """Retrieve market prices from official Agmarknet API, stored DB records, or demo mode."""
    now = datetime.now(timezone.utc)

    # 1. Official live data.gov.in Agmarknet integration
    if settings.MANDI_API_KEY:
        items, cached, fetched_at = fetch_agmarknet_prices(
            settings=settings,
            commodity=commodity,
            state=state,
            district=district,
            market=market,
            limit=limit,
            offset=offset,
            bypass_cache=refresh,
        )
        if date_from:
            items = [i for i in items if i.price_date >= date_from]
        if date_to:
            items = [i for i in items if i.price_date <= date_to]

        if items:
            freshness = "Cached official" if cached else "Newly fetched official"
            notice = (
                f"{freshness} daily mandi prices from Agmarknet via data.gov.in. "
                "Verify arrival quantities and quality grades directly with the APMC yard."
            )
        else:
            notice = "Official Agmarknet API returned no matching records for the selected filters."
        return MarketPricesResponse(
            data_mode="live_official",
            is_demo_data=False,
            provider="Agmarknet (data.gov.in)",
            provider_url=DATA_GOV_PORTAL_URL,
            fetched_at=fetched_at,
            cached=cached,
            notice=notice,
            items=items,
            total=len(items),
        )

    # 2. Stored historical records in PostgreSQL/SQLAlchemy (never mislabeled as live!)
    db_items = _query_db_market_records(
        db=db,
        commodity=commodity,
        state=state,
        district=district,
        market=market,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    if db_items:
        return MarketPricesResponse(
            data_mode="stored_historical",
            is_demo_data=False,
            provider="AGRONEX Stored Historical Market Records",
            provider_url=AGMARKNET_PORTAL_URL,
            fetched_at=now,
            cached=False,
            notice=(
                "Showing stored historical market records (not live quotes). "
                "Configure MANDI_API_KEY in backend/.env for live data.gov.in Agmarknet updates."
            ),
            items=db_items,
            total=len(db_items),
        )

    # 3. Clearly labelled Demonstration Mode when official integration is unavailable
    if allow_demo:
        demo_all = [
            i
            for i in get_demo_market_records()
            if _matches_filter(i, commodity, state, district, market)
        ]
        # Keep latest date per (mandi_name, commodity, variety) for current-view comparison
        latest_map: Dict[Tuple[str, str, str], MarketPriceItem] = {}
        for item in sorted(demo_all, key=lambda x: x.price_date, reverse=True):
            key = (item.mandi_name, item.commodity, item.variety)
            if key not in latest_map:
                latest_map[key] = item
        latest_items = list(latest_map.values())[offset : offset + limit]
        return MarketPricesResponse(
            data_mode="demonstration",
            is_demo_data=True,
            provider="AGRONEX Demonstration Mode (Sample Dataset)",
            provider_url=AGMARKNET_PORTAL_URL,
            fetched_at=now,
            cached=False,
            notice=(
                "DEMONSTRATION DATA ONLY — These are sample Karnataka APMC figures, not live Agmarknet prices. "
                "Configure MANDI_API_KEY in backend/.env to connect official data.gov.in feeds."
            ),
            items=latest_items,
            total=len(latest_items),
        )

    # 4. Honest Unavailable state
    return MarketPricesResponse(
        data_mode="unavailable",
        is_demo_data=False,
        provider="Agmarknet (data.gov.in) — Unconfigured",
        provider_url=DATA_GOV_PORTAL_URL,
        fetched_at=now,
        cached=False,
        notice=(
            "Official Agmarknet integration is unavailable (MANDI_API_KEY is not configured in backend/.env) "
            "and no stored market records match your query. Enable Demonstration Mode to preview the UI."
        ),
        items=[],
        total=0,
    )


def get_market_history(
    db: Session,
    settings: Settings,
    commodity: str,
    state: Optional[str] = None,
    district: Optional[str] = None,
    mandi_name: Optional[str] = None,
    days: int = 30,
    allow_demo: bool = False,
) -> MarketHistoryResponse:
    """Retrieve historical commodity price trends, explicitly tagged as historical."""
    cutoff = date.today() - timedelta(days=days)

    if settings.MANDI_API_KEY:
        live_items, _, _ = fetch_agmarknet_prices(
            settings=settings,
            commodity=commodity,
            state=state,
            district=district,
            market=mandi_name,
            limit=100,
        )
        db_items = _query_db_market_records(
            db=db,
            commodity=commodity,
            state=state,
            district=district,
            market=mandi_name,
            date_from=cutoff,
            limit=100,
        )
        merged: Dict[Tuple[date, str, str], MarketPriceItem] = {}
        for item in db_items + live_items:
            if item.price_date >= cutoff:
                key = (item.price_date, item.mandi_name.strip().lower(), item.variety.strip().lower())
                merged[key] = item
        filtered = sorted(merged.values(), key=lambda x: x.price_date)
        return MarketHistoryResponse(
            commodity=commodity,
            data_mode="live_official",
            is_demo_data=False,
            provider="Agmarknet (data.gov.in)",
            notice=(
                "Historical reporting dates from data.gov.in Agmarknet. "
                "Historical trends do not represent guaranteed future mandi prices."
            ),
            series=[
                MarketHistoryPoint(
                    price_date=i.price_date,
                    mandi_name=i.mandi_name,
                    district=i.district,
                    variety=i.variety,
                    min_price_inr=i.min_price_inr,
                    max_price_inr=i.max_price_inr,
                    modal_price_inr=i.modal_price_inr,
                    arrival_tonnes=i.arrival_tonnes,
                )
                for i in filtered
            ],
        )

    db_items = _query_db_market_records(
        db=db,
        commodity=commodity,
        state=state,
        district=district,
        market=mandi_name,
        date_from=cutoff,
        limit=100,
    )
    if db_items:
        db_sorted = sorted(db_items, key=lambda x: x.price_date)
        return MarketHistoryResponse(
            commodity=commodity,
            data_mode="stored_historical",
            is_demo_data=False,
            provider="AGRONEX Stored Historical Market Records",
            notice="Stored historical trend records (not live daily prices).",
            series=[
                MarketHistoryPoint(
                    price_date=i.price_date,
                    mandi_name=i.mandi_name,
                    district=i.district,
                    variety=i.variety,
                    min_price_inr=i.min_price_inr,
                    max_price_inr=i.max_price_inr,
                    modal_price_inr=i.modal_price_inr,
                    arrival_tonnes=i.arrival_tonnes,
                )
                for i in db_sorted
            ],
        )

    if allow_demo:
        demo_series = sorted(
            [
                i
                for i in get_demo_market_records()
                if _matches_filter(i, commodity, state, district, mandi_name)
                and i.price_date >= cutoff
            ],
            key=lambda x: x.price_date,
        )
        return MarketHistoryResponse(
            commodity=commodity,
            data_mode="demonstration",
            is_demo_data=True,
            provider="AGRONEX Demonstration Mode (Sample Dataset)",
            notice="DEMONSTRATION HISTORICAL DATA ONLY — Sample multi-week trend, not real APMC history.",
            series=[
                MarketHistoryPoint(
                    price_date=i.price_date,
                    mandi_name=i.mandi_name,
                    district=i.district,
                    variety=i.variety,
                    min_price_inr=i.min_price_inr,
                    max_price_inr=i.max_price_inr,
                    modal_price_inr=i.modal_price_inr,
                    arrival_tonnes=i.arrival_tonnes,
                )
                for i in demo_series
            ],
        )

    return MarketHistoryResponse(
        commodity=commodity,
        data_mode="unavailable",
        is_demo_data=False,
        provider="Agmarknet (data.gov.in) — Unconfigured",
        notice="No historical records available while MANDI_API_KEY is unconfigured.",
        series=[],
    )


def compare_markets(
    db: Session,
    settings: Settings,
    payload: MarketCompareRequest,
) -> MarketCompareResponse:
    """Compare candidate markets on modal price, distance, transport cost, and net return.

    Explicitly avoids blindly recommending a market solely by highest gross price.
    """
    prices_res = get_market_prices(
        db=db,
        settings=settings,
        commodity=payload.commodity,
        allow_demo=payload.allow_demo,
        limit=100,
    )

    by_mandi: Dict[str, MarketPriceItem] = {}
    for item in prices_res.items:
        key = item.mandi_name.strip().lower()
        if key not in by_mandi or item.price_date > by_mandi[key].price_date:
            by_mandi[key] = item

    rows: List[MarketComparisonRow] = []
    any_missing_transport = False

    for entry in payload.entries:
        matched = by_mandi.get(entry.mandi_name.strip().lower())
        if matched is None:
            # Substring fallback match for partial mandi name
            matched = next(
                (v for k, v in by_mandi.items() if entry.mandi_name.strip().lower() in k),
                None,
            )

        if matched is None:
            any_missing_transport = any_missing_transport or (entry.transport_cost_inr is None)
            rows.append(
                MarketComparisonRow(
                    mandi_name=entry.mandi_name,
                    district=entry.district,
                    state=entry.state,
                    price_available=False,
                    distance_km=entry.distance_km,
                    transport_cost_inr=entry.transport_cost_inr,
                    handling_cost_inr=entry.handling_cost_inr,
                    notes=(
                        f"No market price record found for '{payload.commodity}' at {entry.mandi_name}. "
                        "Do not assume a price without an APMC quote."
                    ),
                )
            )
            continue

        gross = (matched.modal_price_inr * payload.quantity_quintals).quantize(Decimal("0.01"))
        handling = entry.handling_cost_inr or Decimal("0.00")
        net_return: Optional[Decimal] = None
        note_parts = [f"Quote date: {matched.price_date} ({matched.variety})."]

        if entry.transport_cost_inr is not None:
            net_return = (gross - entry.transport_cost_inr - handling).quantize(Decimal("0.01"))
            note_parts.append(
                f"Estimated net return after ₹{entry.transport_cost_inr} transport"
                + (f" and ₹{handling} handling." if handling > 0 else ".")
            )
        else:
            any_missing_transport = True
            note_parts.append(
                "Enter transportation cost to compute net return; highest gross price alone may not yield highest profit."
            )

        rows.append(
            MarketComparisonRow(
                mandi_name=matched.mandi_name,
                district=matched.district,
                state=matched.state,
                price_available=True,
                variety=matched.variety,
                unit=matched.unit,
                modal_price_inr=matched.modal_price_inr,
                min_price_inr=matched.min_price_inr,
                max_price_inr=matched.max_price_inr,
                price_date=matched.price_date,
                source=matched.source,
                is_demo_data=matched.is_demo_data,
                distance_km=entry.distance_km,
                gross_revenue_inr=gross,
                transport_cost_inr=entry.transport_cost_inr,
                handling_cost_inr=entry.handling_cost_inr,
                estimated_net_return_inr=net_return,
                notes=" ".join(note_parts),
            )
        )

    # Sort by estimated net return when available (never blindly by highest gross modal price!)
    rows.sort(
        key=lambda r: (
            r.estimated_net_return_inr is not None,
            r.estimated_net_return_inr if r.estimated_net_return_inr is not None else Decimal("-1"),
            -(r.distance_km if r.distance_km is not None else 999999.0),
        ),
        reverse=True,
    )

    if any_missing_transport:
        guidance = (
            "Transportation cost is missing for one or more markets. AGRONEX intentionally does NOT "
            "recommend a market based solely on highest modal price—enter freight and handling costs "
            "plus distance and grade differences to compare true net return."
        )
    else:
        guidance = (
            "Comparison reflects estimated net return (modal price × quantity minus entered transport "
            "and handling costs). Confirm live APMC lot grading, moisture deductions, and commission "
            "charges before dispatching produce."
        )

    return MarketCompareResponse(
        commodity=payload.commodity,
        quantity_quintals=payload.quantity_quintals,
        data_mode=prices_res.data_mode,
        is_demo_data=prices_res.is_demo_data,
        rows=rows,
        comparison_guidance=guidance,
    )

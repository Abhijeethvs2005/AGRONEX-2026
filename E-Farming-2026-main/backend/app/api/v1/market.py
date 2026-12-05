from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.languages import LanguageCode
from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.market import (
    MarketCompareRequest,
    MarketCompareResponse,
    MarketHistoryResponse,
    MarketPricesResponse,
)
from app.services.localization_service import localize_texts
from app.services.market_service import (
    compare_markets,
    get_market_history,
    get_market_prices,
)

router = APIRouter(prefix="/market", tags=["market"])


@router.get(
    "/prices",
    response_model=MarketPricesResponse,
    responses={401: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    summary="Search & Filter Agricultural Market Prices",
)
def read_market_prices(
    commodity: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    market: Optional[str] = Query(default=None),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    allow_demo: bool = Query(default=False),
    refresh: bool = Query(default=False),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    _current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MarketPricesResponse:
    """Return official Agmarknet prices, stored historical records, or labelled demo data."""
    return get_market_prices(
        db=db,
        settings=settings,
        commodity=commodity,
        state=state,
        district=district,
        market=market,
        date_from=date_from,
        date_to=date_to,
        allow_demo=allow_demo,
        refresh=refresh,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/history",
    response_model=MarketHistoryResponse,
    responses={401: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    summary="Get Historical Commodity Price Trends",
)
def read_market_history(
    commodity: str = Query(..., min_length=2),
    state: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    mandi_name: Optional[str] = Query(default=None),
    days: int = Query(default=30, ge=7, le=180),
    allow_demo: bool = Query(default=False),
    _current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MarketHistoryResponse:
    """Return historical commodity prices explicitly marked as historical."""
    return get_market_history(
        db=db,
        settings=settings,
        commodity=commodity,
        state=state,
        district=district,
        mandi_name=mandi_name,
        days=days,
        allow_demo=allow_demo,
    )


@router.post(
    "/compare",
    response_model=MarketCompareResponse,
    responses={401: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    summary="Smart Market Comparator (Price, Distance, Transport & Net Return)",
)
def post_market_compare(
    payload: MarketCompareRequest,
    language: Optional[LanguageCode] = Query(default=None),
    _current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MarketCompareResponse:
    """Compare markets using modal price, distance, entered transport cost, and estimated net return."""
    res = compare_markets(db=db, settings=settings, payload=payload)
    if language and language != "en":
        texts = [res.comparison_guidance] + [row.notes for row in res.rows]
        tr = localize_texts(texts, language, settings)
        res.comparison_guidance = tr[0]
        for idx, row in enumerate(res.rows):
            row.notes = tr[idx + 1]
    return res

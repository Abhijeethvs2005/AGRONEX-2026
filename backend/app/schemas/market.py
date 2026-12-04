from datetime import date, datetime
from decimal import Decimal
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

MarketDataMode = Literal[
    "live_official",
    "stored_historical",
    "demonstration",
    "unavailable",
]


class MarketPriceItem(BaseModel):
    """Normalized agricultural market price entry with full provenance."""

    id: Optional[str] = None
    state: str
    district: str
    mandi_name: str
    commodity: str
    variety: str
    grade: Optional[str] = None
    unit: str = "Quintal"
    min_price_inr: Decimal
    max_price_inr: Decimal
    modal_price_inr: Decimal
    arrival_tonnes: Optional[Decimal] = None
    price_date: date
    source: str
    is_historical: bool = False
    is_demo_data: bool = False


class MarketPricesResponse(BaseModel):
    """Searchable agricultural market price listing."""

    data_mode: MarketDataMode
    is_demo_data: bool
    provider: str
    provider_url: Optional[str] = None
    fetched_at: datetime
    cached: bool
    notice: str
    items: List[MarketPriceItem]
    total: int


class MarketHistoryPoint(BaseModel):
    """Single historical price observation for a commodity and market."""

    price_date: date
    mandi_name: str
    district: str
    variety: str
    min_price_inr: Decimal
    max_price_inr: Decimal
    modal_price_inr: Decimal
    arrival_tonnes: Optional[Decimal] = None


class MarketHistoryResponse(BaseModel):
    """Historical price trend response, explicitly marked as historical."""

    commodity: str
    unit: str = "Quintal"
    is_historical: Literal[True] = True
    data_mode: MarketDataMode
    is_demo_data: bool
    provider: str
    notice: str
    series: List[MarketHistoryPoint]


class MarketCompareEntryInput(BaseModel):
    """Single market candidate supplied by the farmer for net-return comparison."""

    mandi_name: str = Field(..., min_length=2, max_length=120)
    district: Optional[str] = Field(default=None, max_length=80)
    state: str = Field(default="Karnataka", min_length=2, max_length=80)
    distance_km: Optional[float] = Field(default=None, ge=0, le=5000)
    transport_cost_inr: Optional[Decimal] = Field(default=None, ge=0, le=1000000)
    handling_cost_inr: Optional[Decimal] = Field(default=None, ge=0, le=1000000)

    @field_validator("mandi_name", "state")
    @classmethod
    def strip_req(cls, value: str) -> str:
        return value.strip()


class MarketCompareRequest(BaseModel):
    """Request payload for the Smart Market Comparator."""

    commodity: str = Field(..., min_length=2, max_length=100)
    quantity_quintals: Decimal = Field(..., gt=0, le=10000)
    allow_demo: bool = False
    entries: List[MarketCompareEntryInput] = Field(..., min_length=1, max_length=10)

    @field_validator("commodity")
    @classmethod
    def strip_commodity(cls, value: str) -> str:
        return value.strip()


class MarketComparisonRow(BaseModel):
    """Comparison row showing market price, distance, transport cost, and net return."""

    mandi_name: str
    district: Optional[str] = None
    state: str
    price_available: bool
    variety: Optional[str] = None
    unit: str = "Quintal"
    modal_price_inr: Optional[Decimal] = None
    min_price_inr: Optional[Decimal] = None
    max_price_inr: Optional[Decimal] = None
    price_date: Optional[date] = None
    source: Optional[str] = None
    is_demo_data: bool = False
    distance_km: Optional[float] = None
    gross_revenue_inr: Optional[Decimal] = None
    transport_cost_inr: Optional[Decimal] = None
    handling_cost_inr: Optional[Decimal] = None
    estimated_net_return_inr: Optional[Decimal] = None
    notes: str


class MarketCompareResponse(BaseModel):
    """Smart Market Comparator output balancing price, distance, transport, and net return."""

    commodity: str
    quantity_quintals: Decimal
    data_mode: MarketDataMode
    is_demo_data: bool
    rows: List[MarketComparisonRow]
    comparison_guidance: str

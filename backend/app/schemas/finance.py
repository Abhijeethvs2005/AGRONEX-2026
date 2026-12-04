from datetime import date, datetime
from decimal import Decimal
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

ExpenseCategory = Literal[
    "seeds",
    "fertilizer",
    "pesticide",
    "labor",
    "machinery",
    "irrigation",
    "transport",
    "other",
]
PaymentMode = Literal["cash", "upi", "bank_transfer", "credit"]
IncomeSourceType = Literal["crop_sale", "subsidy", "fpo_dividend", "byproduct", "other"]


def _strip_opt(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


class ExpenseCreateRequest(BaseModel):
    """Request schema for recording a farm expense in INR."""

    farm_id: Optional[UUID] = None
    crop_id: Optional[UUID] = None
    category: ExpenseCategory
    description: str = Field(..., min_length=2, max_length=250)
    amount_inr: Decimal = Field(..., gt=0, le=100000000)
    expense_date: date
    payment_mode: Optional[PaymentMode] = None

    @field_validator("description")
    @classmethod
    def strip_desc(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Description must contain at least 2 characters")
        return cleaned


class ExpenseUpdateRequest(ExpenseCreateRequest):
    """Request schema for updating an existing expense."""


class ExpenseResponse(BaseModel):
    """Serialized farmer-owned expense entry."""

    id: UUID
    user_id: UUID
    farm_id: Optional[UUID] = None
    farm_name: Optional[str] = None
    crop_id: Optional[UUID] = None
    crop_name: Optional[str] = None
    category: ExpenseCategory
    description: str
    amount_inr: Decimal
    expense_date: date
    payment_mode: Optional[PaymentMode] = None
    created_at: datetime
    updated_at: datetime


class ExpenseListResponse(BaseModel):
    """Filtered list of expenses and exact INR total."""

    items: List[ExpenseResponse]
    total: int
    total_amount_inr: Decimal


class IncomeCreateRequest(BaseModel):
    """Request schema for recording actual harvest or farm income."""

    farm_id: Optional[UUID] = None
    crop_id: Optional[UUID] = None
    source_type: IncomeSourceType = "crop_sale"
    description: str = Field(..., min_length=2, max_length=250)
    quantity_quintals: Optional[Decimal] = Field(default=None, ge=0, le=100000)
    price_per_quintal_inr: Optional[Decimal] = Field(default=None, ge=0, le=1000000)
    amount_inr: Decimal = Field(..., gt=0, le=100000000)
    buyer_or_mandi: Optional[str] = Field(default=None, max_length=160)
    income_date: date

    @field_validator("description")
    @classmethod
    def strip_desc(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Description must contain at least 2 characters")
        return cleaned

    @field_validator("buyer_or_mandi", mode="before")
    @classmethod
    def strip_buyer(cls, value: Optional[str]) -> Optional[str]:
        return _strip_opt(value)


class IncomeUpdateRequest(IncomeCreateRequest):
    """Request schema for updating an income record."""


class IncomeResponse(BaseModel):
    """Serialized farmer-owned actual income entry."""

    id: UUID
    user_id: UUID
    farm_id: Optional[UUID] = None
    farm_name: Optional[str] = None
    crop_id: Optional[UUID] = None
    crop_name: Optional[str] = None
    source_type: IncomeSourceType
    description: str
    quantity_quintals: Optional[Decimal] = None
    price_per_quintal_inr: Optional[Decimal] = None
    amount_inr: Decimal
    buyer_or_mandi: Optional[str] = None
    income_date: date
    created_at: datetime
    updated_at: datetime


class IncomeListResponse(BaseModel):
    """Filtered list of actual income records and total INR sum."""

    items: List[IncomeResponse]
    total: int
    total_amount_inr: Decimal


class ExpenseBreakdownItem(BaseModel):
    """Aggregated expense bucket by category, crop, or farm."""

    key: str
    label: str
    amount_inr: Decimal
    share_pct: float


class MonthlyFinancePoint(BaseModel):
    """Monthly actual expenses, actual income, and net profit/loss."""

    month: str
    expenses_inr: Decimal
    income_inr: Decimal
    net_inr: Decimal


class FinanceAnalyticsResponse(BaseModel):
    """Transparent financial analytics calculated strictly from actual recorded transactions."""

    currency: Literal["INR"] = "INR"
    total_expenses_inr: Decimal
    total_income_inr: Decimal
    net_profit_loss_inr: Decimal
    profit_status: Literal["profit", "loss", "breakeven"]
    expenses_by_category: List[ExpenseBreakdownItem]
    crop_wise_expenses: List[ExpenseBreakdownItem]
    farm_wise_expenses: List[ExpenseBreakdownItem]
    monthly_trends: List[MonthlyFinancePoint]
    transparency_note: str

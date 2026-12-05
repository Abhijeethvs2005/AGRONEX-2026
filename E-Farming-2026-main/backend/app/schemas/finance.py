from datetime import date, datetime
from decimal import Decimal
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

ExpenseCategory = Literal[
    "seeds",
    "fertilizer",
    "fertilizers",
    "pesticide",
    "pesticides",
    "labor",
    "labour",
    "machinery",
    "irrigation",
    "transport",
    "transportation",
    "fuel",
    "land_preparation",
    "equipment_maintenance",
    "electricity",
    "storage",
    "other",
]
PaymentMode = Literal["cash", "upi", "bank_transfer", "credit", "cheque"]
IncomePaymentStatus = Literal["received", "pending", "partial"]
IncomeUnit = Literal["kg", "quintal", "tonne", "bag", "crate", "piece", "litre", "dozen", "other"]
FarmingSeason = Literal["Kharif", "Rabi", "Summer", "Perennial", "Whole Year"]
IncomeSourceType = Literal[
    "crop_sale",
    "harvest_income",
    "subsidy",
    "fpo_dividend",
    "byproduct",
    "other",
]
LoanSchedule = Literal["monthly", "quarterly", "seasonal", "lump_sum", "other"]


def _strip_opt(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


class ExpenseCreateRequest(BaseModel):
    """Request schema for recording a farm expense in INR."""

    farm_id: Optional[UUID] = None
    crop_id: Optional[UUID] = None
    title: Optional[str] = Field(default=None, max_length=140)
    category: ExpenseCategory
    season: Optional[FarmingSeason] = None
    description: str = Field(..., min_length=2, max_length=350)
    amount_inr: Decimal = Field(..., gt=0, le=100000000)
    expense_date: date
    payment_mode: Optional[Literal["cash", "upi", "bank_transfer", "credit"]] = None

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: Optional[str]) -> Optional[str]:
        return _strip_opt(value)

    @field_validator("description")
    @classmethod
    def strip_desc(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Description must contain at least 2 characters")
        return cleaned


class ExpenseUpdateRequest(ExpenseCreateRequest):
    """Request schema for updating an existing expense."""


class ExpenseBreakdownItem(BaseModel):
    """Aggregated amount bucket by category, crop, or farm."""

    key: str
    label: str
    amount_inr: Decimal
    share_pct: float


class MonthlyFinancePoint(BaseModel):
    """Monthly actual expenses, actual income, and net profit/loss."""

    month: str
    expenses_inr: Decimal
    income_inr: Decimal
    received_income_inr: Decimal = Decimal("0.00")
    net_inr: Decimal


class ExpenseResponse(BaseModel):
    """Serialized farmer-owned expense entry."""

    id: UUID
    user_id: UUID
    farm_id: Optional[UUID] = None
    farm_name: Optional[str] = None
    crop_id: Optional[UUID] = None
    crop_name: Optional[str] = None
    title: Optional[str] = None
    category: ExpenseCategory
    season: Optional[FarmingSeason] = None
    description: str
    amount_inr: Decimal
    expense_date: date
    payment_mode: Optional[Literal["cash", "upi", "bank_transfer", "credit"]] = None
    has_receipt: bool = False
    receipt_filename: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ExpenseListResponse(BaseModel):
    """Filtered list of expenses, exact INR total, and period analytics."""

    items: List[ExpenseResponse]
    total: int
    total_amount_inr: Decimal
    current_month_inr: Decimal = Decimal("0.00")
    previous_month_inr: Decimal = Decimal("0.00")
    by_category: List[ExpenseBreakdownItem] = []
    by_crop: List[ExpenseBreakdownItem] = []
    monthly_trends: List[MonthlyFinancePoint] = []


class IncomeCreateRequest(BaseModel):
    """Request schema for recording crop sales, harvest income, or agricultural receipts."""

    farm_id: Optional[UUID] = None
    crop_id: Optional[UUID] = None
    crop_name_text: Optional[str] = Field(default=None, max_length=120)
    season: Optional[FarmingSeason] = None
    source_type: IncomeSourceType = "crop_sale"
    description: str = Field(..., min_length=2, max_length=350)
    quantity: Optional[Decimal] = Field(default=None, ge=0, le=1000000)
    unit: Optional[IncomeUnit] = None
    price_per_unit_inr: Optional[Decimal] = Field(default=None, ge=0, le=10000000)
    quantity_quintals: Optional[Decimal] = Field(default=None, ge=0, le=100000)
    price_per_quintal_inr: Optional[Decimal] = Field(default=None, ge=0, le=1000000)
    amount_inr: Optional[Decimal] = Field(default=None, gt=0, le=100000000)
    payment_status: IncomePaymentStatus = "received"
    received_amount_inr: Optional[Decimal] = Field(default=None, ge=0, le=100000000)
    payment_mode: Optional[PaymentMode] = None
    buyer_or_mandi: Optional[str] = Field(default=None, max_length=160)
    income_date: date
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("description")
    @classmethod
    def strip_desc(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Description must contain at least 2 characters")
        return cleaned

    @field_validator("buyer_or_mandi", "crop_name_text", "notes", mode="before")
    @classmethod
    def strip_opt_fields(cls, value: Optional[str]) -> Optional[str]:
        return _strip_opt(value)

    @model_validator(mode="after")
    def validate_calculations_and_payments(self):
        # Resolve effective quantity & rate (unit-agnostic or legacy quintal fields)
        qty = self.quantity if self.quantity is not None else self.quantity_quintals
        rate = self.price_per_unit_inr if self.price_per_unit_inr is not None else self.price_per_quintal_inr

        if qty is not None and rate is not None and qty > 0 and rate > 0:
            computed = (qty * rate).quantize(Decimal("0.01"))
            self.amount_inr = computed

        if self.amount_inr is None or self.amount_inr <= 0:
            raise ValueError("Total sale amount (amount_inr) must be greater than 0")

        if self.payment_status == "received":
            self.received_amount_inr = self.amount_inr
        elif self.payment_status == "pending":
            self.received_amount_inr = Decimal("0.00")
        elif self.payment_status == "partial":
            if self.received_amount_inr is None:
                raise ValueError("received_amount_inr is required when payment_status is 'partial'")
            if self.received_amount_inr > self.amount_inr:
                raise ValueError("received_amount_inr cannot exceed total amount_inr")
        return self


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
    crop_name_text: Optional[str] = None
    season: Optional[FarmingSeason] = None
    source_type: IncomeSourceType
    description: str
    quantity: Optional[Decimal] = None
    unit: Optional[IncomeUnit] = None
    price_per_unit_inr: Optional[Decimal] = None
    quantity_quintals: Optional[Decimal] = None
    price_per_quintal_inr: Optional[Decimal] = None
    amount_inr: Decimal
    payment_status: IncomePaymentStatus = "received"
    received_amount_inr: Decimal
    pending_amount_inr: Decimal
    payment_mode: Optional[PaymentMode] = None
    buyer_or_mandi: Optional[str] = None
    income_date: date
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class IncomeListResponse(BaseModel):
    """Filtered list of actual income records and cash/pending totals."""

    items: List[IncomeResponse]
    total: int
    total_amount_inr: Decimal
    received_amount_inr: Decimal = Decimal("0.00")
    pending_amount_inr: Decimal = Decimal("0.00")
    current_month_inr: Decimal = Decimal("0.00")
    by_crop: List[ExpenseBreakdownItem] = []
    monthly_trends: List[MonthlyFinancePoint] = []


class CropProfitabilityItem(BaseModel):
    """Combined crop income, expense, and net profit/loss."""

    crop_key: str
    crop_name: str
    total_income_inr: Decimal
    received_income_inr: Decimal
    pending_income_inr: Decimal
    total_expenses_inr: Decimal
    net_profit_loss_inr: Decimal
    profit_status: Literal["profit", "loss", "breakeven"]


class RecentFinancialTransaction(BaseModel):
    """Unified chronological transaction entry for Farm Finance overview."""

    id: UUID
    transaction_type: Literal["income", "expense"]
    title: str
    category_or_source: str
    crop_name: Optional[str] = None
    farm_name: Optional[str] = None
    season: Optional[str] = None
    amount_inr: Decimal
    payment_status: Optional[str] = None
    payment_mode: Optional[str] = None
    transaction_date: date


class LoanCreateRequest(BaseModel):
    """Create a farm loan record (kept strictly separate from farming income)."""

    farm_id: Optional[UUID] = None
    lender_name: str = Field(..., min_length=2, max_length=160)
    loan_purpose: Optional[str] = Field(default=None, max_length=200)
    principal_amount_inr: Decimal = Field(..., gt=0, le=100000000)
    interest_rate_pct: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    loan_date: date
    repayment_schedule: Optional[LoanSchedule] = None
    amount_repaid_inr: Decimal = Field(default=Decimal("0.00"), ge=0, le=100000000)
    interest_paid_inr: Decimal = Field(default=Decimal("0.00"), ge=0, le=100000000)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("lender_name")
    @classmethod
    def strip_lender(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Lender name must contain at least 2 characters")
        return cleaned

    @field_validator("loan_purpose", "notes", mode="before")
    @classmethod
    def strip_opt(cls, value: Optional[str]) -> Optional[str]:
        return _strip_opt(value)

    @model_validator(mode="after")
    def check_repaid_bounds(self):
        if self.amount_repaid_inr > self.principal_amount_inr:
            raise ValueError("amount_repaid_inr cannot exceed principal_amount_inr")
        return self


class LoanUpdateRequest(BaseModel):
    """Update non-corrupting loan metadata."""

    farm_id: Optional[UUID] = None
    lender_name: str = Field(..., min_length=2, max_length=160)
    loan_purpose: Optional[str] = Field(default=None, max_length=200)
    interest_rate_pct: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    loan_date: date
    repayment_schedule: Optional[LoanSchedule] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class LoanRepaymentCreateRequest(BaseModel):
    """Record a loan repayment separating principal vs interest."""

    payment_date: date
    principal_paid_inr: Decimal = Field(default=Decimal("0.00"), ge=0, le=100000000)
    interest_paid_inr: Decimal = Field(default=Decimal("0.00"), ge=0, le=100000000)
    payment_mode: Optional[Literal["cash", "upi", "bank_transfer", "cheque", "other"]] = None
    notes: Optional[str] = Field(default=None, max_length=350)

    @model_validator(mode="after")
    def require_positive_payment(self):
        if (self.principal_paid_inr + self.interest_paid_inr) <= 0:
            raise ValueError("At least one of principal_paid_inr or interest_paid_inr must be greater than 0")
        return self


class LoanRepaymentResponse(BaseModel):
    """Serialized loan repayment entry."""

    id: UUID
    loan_id: UUID
    payment_date: date
    principal_paid_inr: Decimal
    interest_paid_inr: Decimal
    payment_mode: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime


class LoanResponse(BaseModel):
    """Serialized agricultural loan with computed balances."""

    id: UUID
    user_id: UUID
    farm_id: Optional[UUID] = None
    farm_name: Optional[str] = None
    lender_name: str
    loan_purpose: Optional[str] = None
    principal_amount_inr: Decimal
    interest_rate_pct: Decimal
    loan_date: date
    repayment_schedule: Optional[LoanSchedule] = None
    amount_repaid_inr: Decimal
    interest_paid_inr: Decimal
    outstanding_principal_inr: Decimal
    status: Literal["active", "closed"]
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class LoanPortfolioSummary(BaseModel):
    """Summary of recorded agricultural loans (excluded from farming income)."""

    total_loans_count: int = 0
    active_loans_count: int = 0
    total_principal_inr: Decimal = Decimal("0.00")
    total_principal_repaid_inr: Decimal = Decimal("0.00")
    total_interest_paid_inr: Decimal = Decimal("0.00")
    total_outstanding_principal_inr: Decimal = Decimal("0.00")


class LoanListResponse(BaseModel):
    """Farmer's loan records + aggregate portfolio summary."""

    items: List[LoanResponse]
    summary: LoanPortfolioSummary


class FinanceAnalyticsResponse(BaseModel):
    """Centralized INR financial analytics calculated strictly from actual recorded transactions."""

    currency: Literal["INR"] = "INR"
    total_expenses_inr: Decimal
    total_income_inr: Decimal
    received_income_inr: Decimal = Decimal("0.00")
    pending_receivables_inr: Decimal = Decimal("0.00")
    net_profit_loss_inr: Decimal
    profit_status: Literal["profit", "loss", "breakeven"]
    current_month_expenses_inr: Decimal = Decimal("0.00")
    previous_month_expenses_inr: Decimal = Decimal("0.00")
    current_month_income_inr: Decimal = Decimal("0.00")
    expenses_by_category: List[ExpenseBreakdownItem]
    crop_wise_expenses: List[ExpenseBreakdownItem]
    farm_wise_expenses: List[ExpenseBreakdownItem]
    crop_wise_profitability: List[CropProfitabilityItem] = []
    monthly_trends: List[MonthlyFinancePoint]
    recent_transactions: List[RecentFinancialTransaction] = []
    loan_summary: LoanPortfolioSummary = LoanPortfolioSummary()
    transparency_note: str

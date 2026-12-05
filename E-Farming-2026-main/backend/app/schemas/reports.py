from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel

from app.schemas.finance import (
    CropProfitabilityItem,
    ExpenseBreakdownItem,
    LoanPortfolioSummary,
    MonthlyFinancePoint,
)

ReportType = Literal[
    "overall_financial",
    "income_expense",
    "monthly_pnl",
    "crop_profitability",
    "expense_category",
    "crop_sales",
    "harvest_income",
]


class ReportSummaryMetrics(BaseModel):
    """Unified summary metrics matching Farm Finance calculations."""

    total_income_inr: Decimal
    received_income_inr: Decimal
    pending_receivables_inr: Decimal
    total_expenses_inr: Decimal
    net_profit_loss_inr: Decimal
    profit_status: Literal["profit", "loss", "breakeven"]
    record_count: int
    loan_summary: LoanPortfolioSummary = LoanPortfolioSummary()


class FarmReportResponse(BaseModel):
    """Structured database-backed agricultural financial report."""

    report_type: ReportType
    report_title: str
    generated_at: datetime
    date_range_label: str
    filters: Dict[str, Any]
    has_data: bool
    empty_message: Optional[str] = None
    summary: ReportSummaryMetrics
    calculation_summary: str
    monthly_series: List[MonthlyFinancePoint] = []
    category_breakdown: List[ExpenseBreakdownItem] = []
    crop_profitability: List[CropProfitabilityItem] = []
    columns: List[str]
    rows: List[Dict[str, Any]]

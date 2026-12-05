import csv
import io
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.security import AuthenticatedUser
from app.models.user_profile import UserProfile
from app.schemas.reports import FarmReportResponse, ReportSummaryMetrics, ReportType
from app.services.finance_service import (
    _category_label,
    get_finance_analytics,
    list_expenses_for_user,
    list_income_for_user,
)
from app.services.pdf_generator import build_report_pdf

REPORT_TITLES: Dict[ReportType, str] = {
    "overall_financial": "Overall Farm Financial Report",
    "income_expense": "Income & Expense Transaction Report",
    "monthly_pnl": "Monthly Profit & Loss Report",
    "crop_profitability": "Crop-Wise Profitability Report",
    "expense_category": "Expense Category Breakdown Report",
    "crop_sales": "Crop Sales Report",
    "harvest_income": "Harvest Income Report",
}


def _date_range_label(
    from_date: Optional[date],
    to_date: Optional[date],
    month: Optional[int],
    year: Optional[int],
) -> str:
    if from_date and to_date:
        return f"{from_date.isoformat()} to {to_date.isoformat()}"
    if from_date:
        return f"From {from_date.isoformat()}"
    if to_date:
        return f"Up to {to_date.isoformat()}"
    if year and month:
        return f"{year}-{month:02d}"
    if year:
        return f"Year {year}"
    if month:
        return f"Month {month:02d} (All Years)"
    return "All Recorded Dates"


def _csv_safe_cell(val: Any) -> str:
    text = "" if val is None else str(val)
    if text and text[0] in ("=", "+", "-", "@"):
        return "'" + text
    return text


def generate_farm_report(
    current_user: AuthenticatedUser,
    db: Session,
    report_type: ReportType = "overall_financial",
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    season: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    month: Optional[int] = None,
    year: Optional[int] = None,
) -> FarmReportResponse:
    """Generate a deterministic report using the exact same financial service as Farm Finance."""
    analytics = get_finance_analytics(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
    )
    expenses_res = list_expenses_for_user(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
        limit=500,
    )
    income_res = list_income_for_user(
        current_user=current_user,
        db=db,
        farm_id=farm_id,
        crop_id=crop_id,
        season=season,
        from_date=from_date,
        to_date=to_date,
        month=month,
        year=year,
        limit=500,
    )

    columns: List[str] = []
    rows: List[Dict[str, Any]] = []

    if report_type == "overall_financial":
        columns = ["Date", "Type", "Title / Description", "Category / Source", "Crop", "Status", "Amount (INR)"]
        combined = []
        for inc in income_res.items:
            combined.append(
                {
                    "_sort": inc.income_date.isoformat(),
                    "Date": inc.income_date.isoformat(),
                    "Type": "Income",
                    "Title / Description": inc.description,
                    "Category / Source": inc.source_type.replace("_", " ").title(),
                    "Crop": inc.crop_name or "General",
                    "Status": inc.payment_status.title(),
                    "Amount (INR)": str(inc.amount_inr),
                }
            )
        for exp in expenses_res.items:
            combined.append(
                {
                    "_sort": exp.expense_date.isoformat(),
                    "Date": exp.expense_date.isoformat(),
                    "Type": "Expense",
                    "Title / Description": exp.title or exp.description,
                    "Category / Source": _category_label(exp.category),
                    "Crop": exp.crop_name or "General",
                    "Status": (exp.payment_mode or "Recorded").replace("_", " ").title(),
                    "Amount (INR)": str(exp.amount_inr),
                }
            )
        combined.sort(key=lambda r: r["_sort"], reverse=True)
        for r in combined:
            r.pop("_sort", None)
        rows = combined

    elif report_type == "income_expense":
        columns = ["Date", "Type", "Crop", "Season", "Particulars", "Payment Status / Mode", "Amount (INR)"]
        combined = []
        for inc in income_res.items:
            combined.append(
                {
                    "_sort": inc.income_date.isoformat(),
                    "Date": inc.income_date.isoformat(),
                    "Type": "Income",
                    "Crop": inc.crop_name or "General",
                    "Season": inc.season or "-",
                    "Particulars": inc.description,
                    "Payment Status / Mode": f"{inc.payment_status.title()} ({inc.payment_mode or 'N/A'})",
                    "Amount (INR)": str(inc.amount_inr),
                }
            )
        for exp in expenses_res.items:
            combined.append(
                {
                    "_sort": exp.expense_date.isoformat(),
                    "Date": exp.expense_date.isoformat(),
                    "Type": "Expense",
                    "Crop": exp.crop_name or "General",
                    "Season": exp.season or "-",
                    "Particulars": exp.title or exp.description,
                    "Payment Status / Mode": (exp.payment_mode or "Recorded").replace("_", " ").title(),
                    "Amount (INR)": str(exp.amount_inr),
                }
            )
        combined.sort(key=lambda r: r["_sort"], reverse=True)
        for r in combined:
            r.pop("_sort", None)
        rows = combined

    elif report_type == "monthly_pnl":
        columns = ["Month", "Income (INR)", "Cash Received (INR)", "Expenses (INR)", "Net Profit/Loss (INR)"]
        rows = [
            {
                "Month": pt.month,
                "Income (INR)": str(pt.income_inr),
                "Cash Received (INR)": str(pt.received_income_inr),
                "Expenses (INR)": str(pt.expenses_inr),
                "Net Profit/Loss (INR)": str(pt.net_inr),
            }
            for pt in analytics.monthly_trends
        ]

    elif report_type == "crop_profitability":
        columns = ["Crop", "Total Income (INR)", "Cash Received (INR)", "Pending (INR)", "Expenses (INR)", "Net Profit/Loss (INR)", "Status"]
        rows = [
            {
                "Crop": c.crop_name,
                "Total Income (INR)": str(c.total_income_inr),
                "Cash Received (INR)": str(c.received_income_inr),
                "Pending (INR)": str(c.pending_income_inr),
                "Expenses (INR)": str(c.total_expenses_inr),
                "Net Profit/Loss (INR)": str(c.net_profit_loss_inr),
                "Status": c.profit_status.title(),
            }
            for c in analytics.crop_wise_profitability
        ]

    elif report_type == "expense_category":
        columns = ["Date", "Category", "Title / Description", "Crop", "Season", "Payment Mode", "Amount (INR)"]
        rows = [
            {
                "Date": exp.expense_date.isoformat(),
                "Category": _category_label(exp.category),
                "Title / Description": exp.title or exp.description,
                "Crop": exp.crop_name or "General",
                "Season": exp.season or "-",
                "Payment Mode": (exp.payment_mode or "-").replace("_", " ").title(),
                "Amount (INR)": str(exp.amount_inr),
            }
            for exp in expenses_res.items
        ]

    elif report_type in {"crop_sales", "harvest_income"}:
        allowed_sources = {"crop_sale"} if report_type == "crop_sales" else {"crop_sale", "harvest_income", "byproduct"}
        filtered_inc = [inc for inc in income_res.items if inc.source_type in allowed_sources]
        columns = [
            "Sale Date",
            "Crop",
            "Quantity",
            "Unit",
            "Rate / Unit (INR)",
            "Total Amount (INR)",
            "Received (INR)",
            "Pending (INR)",
            "Buyer / Mandi",
            "Status",
        ]
        rows = [
            {
                "Sale Date": inc.income_date.isoformat(),
                "Crop": inc.crop_name or "General",
                "Quantity": str(inc.quantity) if inc.quantity is not None else "-",
                "Unit": inc.unit or "-",
                "Rate / Unit (INR)": str(inc.price_per_unit_inr) if inc.price_per_unit_inr is not None else "-",
                "Total Amount (INR)": str(inc.amount_inr),
                "Received (INR)": str(inc.received_amount_inr),
                "Pending (INR)": str(inc.pending_amount_inr),
                "Buyer / Mandi": inc.buyer_or_mandi or "-",
                "Status": inc.payment_status.title(),
            }
            for inc in filtered_inc
        ]

    has_data = len(rows) > 0
    empty_message = (
        None
        if has_data
        else "No financial transactions match the selected filters yet. Record farm expenses or crop income first to populate this report."
    )

    calc_summary = (
        f"Total Income: INR {analytics.total_income_inr} | "
        f"Cash Received: INR {analytics.received_income_inr} | "
        f"Pending Receivables: INR {analytics.pending_receivables_inr} | "
        f"Total Expenses: INR {analytics.total_expenses_inr} | "
        f"Net Operating Profit/Loss: INR {analytics.net_profit_loss_inr} ({analytics.profit_status.upper()}). "
        f"Note: Agricultural loans (Outstanding Principal: INR {analytics.loan_summary.total_outstanding_principal_inr}) "
        f"are tracked separately and excluded from operating income."
    )

    return FarmReportResponse(
        report_type=report_type,
        report_title=REPORT_TITLES[report_type],
        generated_at=datetime.now(timezone.utc),
        date_range_label=_date_range_label(from_date, to_date, month, year),
        filters={
            "farm_id": str(farm_id) if farm_id else None,
            "crop_id": str(crop_id) if crop_id else None,
            "season": season,
            "from_date": from_date.isoformat() if from_date else None,
            "to_date": to_date.isoformat() if to_date else None,
            "month": month,
            "year": year,
        },
        has_data=has_data,
        empty_message=empty_message,
        summary=ReportSummaryMetrics(
            total_income_inr=analytics.total_income_inr,
            received_income_inr=analytics.received_income_inr,
            pending_receivables_inr=analytics.pending_receivables_inr,
            total_expenses_inr=analytics.total_expenses_inr,
            net_profit_loss_inr=analytics.net_profit_loss_inr,
            profit_status=analytics.profit_status,
            record_count=len(rows),
            loan_summary=analytics.loan_summary,
        ),
        calculation_summary=calc_summary,
        monthly_series=analytics.monthly_trends,
        category_breakdown=analytics.expenses_by_category,
        crop_profitability=analytics.crop_wise_profitability,
        columns=columns,
        rows=rows,
    )


def export_report_csv(report: FarmReportResponse) -> bytes:
    """Serialize report header metadata, totals, and detailed rows to CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Report Title", report.report_title])
    writer.writerow(["Date Range", report.date_range_label])
    writer.writerow(["Generated At (UTC)", report.generated_at.strftime("%Y-%m-%d %H:%M:%S UTC")])
    writer.writerow(["Total Income (INR)", str(report.summary.total_income_inr)])
    writer.writerow(["Cash Received (INR)", str(report.summary.received_income_inr)])
    writer.writerow(["Pending Receivables (INR)", str(report.summary.pending_receivables_inr)])
    writer.writerow(["Total Expenses (INR)", str(report.summary.total_expenses_inr)])
    writer.writerow(["Net Profit/Loss (INR)", str(report.summary.net_profit_loss_inr)])
    writer.writerow(["Calculation Summary", report.calculation_summary])
    writer.writerow([])
    writer.writerow(report.columns)
    for row in report.rows:
        writer.writerow([_csv_safe_cell(row.get(col, "")) for col in report.columns])
    return buf.getvalue().encode("utf-8-sig")


def export_report_pdf(report: FarmReportResponse, db: Session, user_id: str) -> bytes:
    """Render report metadata, summary totals, and detailed table into a valid PDF."""
    profile = db.get(UserProfile, uuid.UUID(user_id))
    farmer_label = profile.full_name if profile and profile.full_name else "AGRONEX Farmer"
    subtitle = [
        f"Farmer: {farmer_label} | Period: {report.date_range_label}",
        f"Generated: {report.generated_at.strftime('%Y-%m-%d %H:%M UTC')} | Records: {report.summary.record_count}",
    ]
    summary_lines = [
        f"Total Farm Income      : INR {report.summary.total_income_inr}",
        f"Cash Received          : INR {report.summary.received_income_inr}",
        f"Pending Receivables    : INR {report.summary.pending_receivables_inr}",
        f"Total Farm Expenses    : INR {report.summary.total_expenses_inr}",
        f"Net Operating P&L      : INR {report.summary.net_profit_loss_inr} ({report.summary.profit_status.upper()})",
        f"Outstanding Loan Princ.: INR {report.summary.loan_summary.total_outstanding_principal_inr} (excluded from income)",
    ]
    table_rows = [[str(row.get(col, "")) for col in report.columns] for row in report.rows]
    return build_report_pdf(
        title=report.report_title,
        subtitle_lines=subtitle,
        summary_lines=summary_lines,
        table_headers=report.columns,
        table_rows=table_rows,
        footer_notes=[report.calculation_summary],
    )

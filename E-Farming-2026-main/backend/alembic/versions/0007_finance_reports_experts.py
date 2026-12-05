"""Expand finance (expenses, income, loans) and add Expert Connect tables.

Revision ID: 0007_finance_reports_experts
Revises: 0006_multilingual_languages
Create Date: 2026-12-05
"""

from pathlib import Path

from alembic import op

revision = "0007_finance_reports_experts"
down_revision = "0006_multilingual_languages"
branch_labels = None
depends_on = None

SQL_PATH = (
    Path(__file__).resolve().parents[2]
    / "supabase"
    / "migrations"
    / "007_finance_reports_experts.sql"
)


def upgrade() -> None:
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS public.consultation_responses CASCADE;
        DROP TABLE IF EXISTS public.consultation_requests CASCADE;
        DROP TABLE IF EXISTS public.expert_profiles CASCADE;
        DROP TABLE IF EXISTS public.loan_repayments CASCADE;
        DROP TABLE IF EXISTS public.loans CASCADE;
        """
    )

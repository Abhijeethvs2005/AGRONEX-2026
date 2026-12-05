"""Initial 12-table AGRONEX schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-04
"""

from pathlib import Path

from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).resolve().parents[2] / "supabase" / "migrations" / "001_initial_schema.sql"


def upgrade() -> None:
    """Apply the reproducible PostgreSQL DDL + RLS migration script."""
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


def downgrade() -> None:
    """Drop AGRONEX tables in reverse dependency order."""
    tables = [
        "crop_health_records",
        "market_price_records",
        "notifications",
        "ai_messages",
        "ai_conversations",
        "income",
        "expenses",
        "soil_records",
        "crop_activities",
        "crops",
        "farms",
        "user_profiles",
    ]
    for tbl in tables:
        op.execute(f"DROP TABLE IF EXISTS public.{tbl} CASCADE;")
    op.execute("DROP FUNCTION IF EXISTS public.set_updated_at();")

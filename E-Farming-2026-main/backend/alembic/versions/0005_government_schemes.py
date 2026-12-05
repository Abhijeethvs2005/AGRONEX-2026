"""Add government_schemes and scheme_eligibility_checks tables.

Revision ID: 0005_government_schemes
Revises: 0004_soil_and_crop_doctor
Create Date: 2026-12-05
"""

from pathlib import Path

from alembic import op

revision = "0005_government_schemes"
down_revision = "0004_soil_and_crop_doctor"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).resolve().parents[2] / "supabase" / "migrations" / "005_government_schemes.sql"


def upgrade() -> None:
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS public.scheme_eligibility_checks;
        DROP TABLE IF EXISTS public.government_schemes;
        """
    )

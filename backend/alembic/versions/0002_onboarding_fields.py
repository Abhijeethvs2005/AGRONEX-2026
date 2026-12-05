"""Add farmer onboarding and farm area unit fields.

Revision ID: 0002_onboarding_fields
Revises: 0001_initial_schema
Create Date: 2026-12-04
"""

from pathlib import Path

from alembic import op

revision = "0002_onboarding_fields"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).resolve().parents[2] / "supabase" / "migrations" / "002_onboarding_fields.sql"


def upgrade() -> None:
    """Apply onboarding and farm detail fields."""
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


def downgrade() -> None:
    """Revert onboarding and farm detail columns."""
    op.execute(
        """
        ALTER TABLE public.farms
          DROP CONSTRAINT IF EXISTS ck_farms_area_unit,
          DROP CONSTRAINT IF EXISTS ck_farms_land_area_positive,
          DROP COLUMN IF EXISTS area_unit,
          DROP COLUMN IF EXISTS land_area,
          DROP COLUMN IF EXISTS location;
        ALTER TABLE public.user_profiles
          DROP CONSTRAINT IF EXISTS ck_user_profiles_category,
          DROP CONSTRAINT IF EXISTS ck_user_profiles_experience_non_negative,
          DROP COLUMN IF EXISTS farmer_category,
          DROP COLUMN IF EXISTS farming_experience_years,
          DROP COLUMN IF EXISTS email;
        """
    )

"""Add Soil Health Card micronutrients and AI Crop Doctor fields.

Revision ID: 0004_soil_and_crop_doctor
Revises: 0003_rag_knowledge_base
Create Date: 2026-12-04
"""

from pathlib import Path

from alembic import op

revision = "0004_soil_and_crop_doctor"
down_revision = "0003_rag_knowledge_base"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).resolve().parents[2] / "supabase" / "migrations" / "004_soil_and_crop_doctor.sql"


def upgrade() -> None:
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE public.soil_records
          DROP COLUMN IF EXISTS micronutrients,
          DROP COLUMN IF EXISTS soil_health_card_number;
        ALTER TABLE public.crop_health_records
          DROP COLUMN IF EXISTS predictions_json,
          DROP COLUMN IF EXISTS limitations_note,
          DROP COLUMN IF EXISTS supported_crop,
          DROP COLUMN IF EXISTS image_sha256,
          DROP COLUMN IF EXISTS original_filename;
        """
    )

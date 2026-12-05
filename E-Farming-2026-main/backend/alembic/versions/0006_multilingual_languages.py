"""Expand preferred_language and ai_conversations language constraints to 12 Indian languages.

Revision ID: 0006_multilingual_languages
Revises: 0005_government_schemes
Create Date: 2026-12-05
"""

from pathlib import Path

from alembic import op

revision = "0006_multilingual_languages"
down_revision = "0005_government_schemes"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).resolve().parents[2] / "supabase" / "migrations" / "006_multilingual_languages.sql"


def upgrade() -> None:
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE public.user_profiles
          DROP CONSTRAINT IF EXISTS ck_user_profiles_preferred_language;
        ALTER TABLE public.user_profiles
          ADD CONSTRAINT user_profiles_preferred_language_check
          CHECK (preferred_language IN ('en', 'kn'));

        ALTER TABLE public.ai_conversations
          DROP CONSTRAINT IF EXISTS ck_ai_conversations_language;
        ALTER TABLE public.ai_conversations
          ADD CONSTRAINT ai_conversations_language_check
          CHECK (language IN ('en', 'kn'));
        """
    )

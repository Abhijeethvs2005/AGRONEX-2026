"""Add knowledge_chunks table and pgvector index for RAG.

Revision ID: 0003_rag_knowledge_base
Revises: 0002_onboarding_fields
Create Date: 2026-12-04
"""

from pathlib import Path

from alembic import op

revision = "0003_rag_knowledge_base"
down_revision = "0002_onboarding_fields"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).resolve().parents[2] / "supabase" / "migrations" / "003_rag_knowledge_base.sql"


def upgrade() -> None:
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS public.knowledge_chunks CASCADE;")

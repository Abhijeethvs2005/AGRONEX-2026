import uuid
from typing import Any, List, Optional

from sqlalchemy import JSON, Index, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class KnowledgeChunk(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Chunked verified agricultural knowledge base passage and embedding."""

    __tablename__ = "knowledge_chunks"
    __table_args__ = (
        Index("idx_knowledge_chunks_crop", "crop_topic"),
        Index("idx_knowledge_chunks_source", "source_document"),
    )

    source_document: Mapped[str] = mapped_column(Text, nullable=False)
    source_title: Mapped[str] = mapped_column(Text, nullable=False)
    authority: Mapped[str] = mapped_column(Text, nullable=False)
    crop_topic: Mapped[str] = mapped_column(Text, nullable=False, default="General")
    region: Mapped[str] = mapped_column(Text, nullable=False, default="Karnataka")
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # Stored as JSON array for dialect-agnostic compatibility (SQLite tests + fallback);
    # PostgreSQL migration also creates a native pgvector `embedding_vector vector(768)` column.
    embedding_json: Mapped[Optional[List[float]]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=True
    )
    metadata_json: Mapped[Optional[Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=True
    )

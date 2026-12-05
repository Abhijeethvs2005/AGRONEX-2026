import uuid
from typing import TYPE_CHECKING, Any, List, Optional

from sqlalchemy import JSON, Boolean, CheckConstraint, ForeignKey, Index, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user_profile import UserProfile


class AIConversation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """AI Farming Assistant conversation thread owned by a farmer."""

    __tablename__ = "ai_conversations"
    __table_args__ = (
        CheckConstraint(
            "language IN ('en', 'hi', 'kn', 'te', 'ta', 'ml', 'mr', 'gu', 'bn', 'pa', 'or', 'as')",
            name="ck_ai_conversations_language",
        ),
        Index("idx_ai_conversations_user_id", "user_id"),
        Index("idx_ai_conversations_farm_id", "farm_id"),
        Index("idx_ai_conversations_user_updated", "user_id", "updated_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    farm_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("farms.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(
        Text, nullable=False, default="New Farming Inquiry", server_default="New Farming Inquiry"
    )
    language: Mapped[str] = mapped_column(
        Text, nullable=False, default="en", server_default="en"
    )
    is_archived: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    owner: Mapped["UserProfile"] = relationship(back_populates="ai_conversations")
    messages: Mapped[List["AIMessage"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan"
    )


class AIMessage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Individual prompt or RAG-cited assistant response inside a conversation."""

    __tablename__ = "ai_messages"
    __table_args__ = (
        CheckConstraint(
            "sender_role IN ('user', 'assistant', 'system')",
            name="ck_ai_messages_sender_role",
        ),
        Index("idx_ai_messages_user_id", "user_id"),
        Index("idx_ai_messages_conversation_id", "conversation_id"),
        Index("idx_ai_messages_conv_created", "conversation_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("ai_conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    sender_role: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations: Mapped[Optional[Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=True
    )
    model_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    conversation: Mapped["AIConversation"] = relationship(back_populates="messages")

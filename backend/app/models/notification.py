import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user_profile import UserProfile


class Notification(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Farmer-targeted advisory, weather, market, or system notification."""

    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            "category IN ('weather', 'pest', 'market', 'activity', 'scheme', 'system')",
            name="ck_notifications_category",
        ),
        CheckConstraint(
            "severity IN ('info', 'warning', 'alert')",
            name="ck_notifications_severity",
        ),
        Index("idx_notifications_user_id", "user_id"),
        Index("idx_notifications_farm_id", "farm_id"),
        Index("idx_notifications_user_read_created", "user_id", "is_read", "created_at"),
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
    category: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(
        Text, nullable=False, default="info", server_default="info"
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    owner: Mapped["UserProfile"] = relationship(back_populates="notifications")

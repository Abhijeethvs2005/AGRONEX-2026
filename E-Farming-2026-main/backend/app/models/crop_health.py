import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import JSON, Boolean, CheckConstraint, ForeignKey, Index, Numeric, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user_profile import UserProfile


class CropHealthRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Plant disease scan / AI Crop Doctor record owned by a farmer."""

    __tablename__ = "crop_health_records"
    __table_args__ = (
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_crop_health_confidence_range",
        ),
        CheckConstraint(
            "severity IS NULL OR severity IN ('healthy', 'low', 'moderate', 'severe')",
            name="ck_crop_health_severity",
        ),
        CheckConstraint(
            "status IN ('pending', 'analyzed', 'model_not_trained', 'unsupported_crop', 'failed')",
            name="ck_crop_health_status",
        ),
        Index("idx_crop_health_user_id", "user_id"),
        Index("idx_crop_health_farm_id", "farm_id"),
        Index("idx_crop_health_crop_id", "crop_id"),
        Index("idx_crop_health_user_created", "user_id", "created_at"),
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
    crop_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("crops.id", ondelete="SET NULL"),
        nullable=True,
    )
    crop_name: Mapped[str] = mapped_column(Text, nullable=False)
    original_filename: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    image_sha256: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    supported_crop: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    predicted_condition: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4), nullable=True)
    severity: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    advisory_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    limitations_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    predictions_json: Mapped[Optional[Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=True
    )
    model_version: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="pending", server_default="pending"
    )

    owner: Mapped["UserProfile"] = relationship(back_populates="crop_health_records")

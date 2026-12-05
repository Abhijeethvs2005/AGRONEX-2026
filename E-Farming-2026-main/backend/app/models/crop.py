import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Numeric, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.farm import Farm
    from app.models.user_profile import UserProfile


class Crop(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Crop cycle planted on a farmer's parcel."""

    __tablename__ = "crops"
    __table_args__ = (
        CheckConstraint("planted_area_acres > 0", name="ck_crops_planted_area_positive"),
        CheckConstraint(
            "season IN ('Kharif', 'Rabi', 'Summer', 'Perennial')",
            name="ck_crops_season",
        ),
        CheckConstraint(
            "status IN ('planned', 'active', 'harvested', 'failed')",
            name="ck_crops_status",
        ),
        Index("idx_crops_user_id", "user_id"),
        Index("idx_crops_farm_id", "farm_id"),
        Index("idx_crops_user_status", "user_id", "status"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    farm_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("farms.id", ondelete="CASCADE"),
        nullable=False,
    )
    crop_name: Mapped[str] = mapped_column(Text, nullable=False)
    variety: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    season: Mapped[str] = mapped_column(Text, nullable=False)
    sowing_date: Mapped[date] = mapped_column(Date, nullable=False)
    expected_harvest_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    actual_harvest_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    planted_area_acres: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    growth_stage: Mapped[str] = mapped_column(
        Text, nullable=False, default="sowing", server_default="sowing"
    )
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="active", server_default="active"
    )
    expected_yield_quintals: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    owner: Mapped["UserProfile"] = relationship(back_populates="crops")
    farm: Mapped["Farm"] = relationship(back_populates="crops")
    activities: Mapped[List["CropActivity"]] = relationship(
        back_populates="crop", cascade="all, delete-orphan"
    )


class CropActivity(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Scheduled or completed agronomic activity tied to a crop."""

    __tablename__ = "crop_activities"
    __table_args__ = (
        CheckConstraint(
            "activity_type IN ('sowing', 'irrigation', 'fertilizer', 'weeding', 'pest_control', 'harvest', 'inspection', 'other')",
            name="ck_crop_activities_type",
        ),
        CheckConstraint(
            "status IN ('scheduled', 'in_progress', 'completed', 'skipped')",
            name="ck_crop_activities_status",
        ),
        Index("idx_crop_activities_user_id", "user_id"),
        Index("idx_crop_activities_crop_id", "crop_id"),
        Index("idx_crop_activities_crop_schedule", "crop_id", "scheduled_date"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    crop_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("crops.id", ondelete="CASCADE"),
        nullable=False,
    )
    activity_type: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="scheduled", server_default="scheduled"
    )

    crop: Mapped["Crop"] = relationship(back_populates="activities")

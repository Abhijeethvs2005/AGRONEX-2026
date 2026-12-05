import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Numeric, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.crop import Crop
    from app.models.soil import SoilRecord
    from app.models.user_profile import UserProfile


class Farm(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Land parcel owned by a farmer."""

    __tablename__ = "farms"
    __table_args__ = (
        CheckConstraint("land_area > 0", name="ck_farms_land_area_positive"),
        CheckConstraint("area_acres > 0", name="ck_farms_area_acres_positive"),
        CheckConstraint(
            "area_unit IN ('acres', 'hectares', 'guntas')",
            name="ck_farms_area_unit",
        ),
        CheckConstraint(
            "irrigation_type IN ('rainfed', 'canal', 'borewell', 'drip', 'sprinkler', 'mixed')",
            name="ck_farms_irrigation_type",
        ),
        Index("idx_farms_user_id", "user_id"),
        Index("idx_farms_district_taluk", "district", "taluk"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    survey_number: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    district: Mapped[str] = mapped_column(Text, nullable=False)
    taluk: Mapped[str] = mapped_column(Text, nullable=False)
    village: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    agro_climatic_zone: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    land_area: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    area_unit: Mapped[str] = mapped_column(
        Text, nullable=False, default="acres", server_default="acres"
    )
    area_acres: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    soil_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    irrigation_type: Mapped[str] = mapped_column(
        Text, nullable=False, default="rainfed", server_default="rainfed"
    )
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    owner: Mapped["UserProfile"] = relationship(back_populates="farms")
    crops: Mapped[List["Crop"]] = relationship(
        back_populates="farm", cascade="all, delete-orphan"
    )
    soil_records: Mapped[List["SoilRecord"]] = relationship(
        back_populates="farm", cascade="all, delete-orphan"
    )

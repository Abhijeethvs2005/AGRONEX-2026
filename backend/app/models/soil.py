import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, Optional

from sqlalchemy import JSON, CheckConstraint, Date, ForeignKey, Index, Numeric, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.farm import Farm
    from app.models.user_profile import UserProfile


class SoilRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Soil test and Soil Health Card nutrient profile recorded for a farm parcel."""

    __tablename__ = "soil_records"
    __table_args__ = (
        CheckConstraint("ph_level IS NULL OR (ph_level >= 0 AND ph_level <= 14)", name="ck_soil_ph_range"),
        CheckConstraint("ec_ds_m IS NULL OR ec_ds_m >= 0", name="ck_soil_ec_non_negative"),
        CheckConstraint(
            "organic_carbon_pct IS NULL OR (organic_carbon_pct >= 0 AND organic_carbon_pct <= 100)",
            name="ck_soil_oc_range",
        ),
        CheckConstraint("nitrogen_kg_ha IS NULL OR nitrogen_kg_ha >= 0", name="ck_soil_n_non_negative"),
        CheckConstraint("phosphorus_kg_ha IS NULL OR phosphorus_kg_ha >= 0", name="ck_soil_p_non_negative"),
        CheckConstraint("potassium_kg_ha IS NULL OR potassium_kg_ha >= 0", name="ck_soil_k_non_negative"),
        CheckConstraint(
            "moisture_pct IS NULL OR (moisture_pct >= 0 AND moisture_pct <= 100)",
            name="ck_soil_moisture_range",
        ),
        Index("idx_soil_records_user_id", "user_id"),
        Index("idx_soil_records_farm_id", "farm_id"),
        Index("idx_soil_records_farm_date", "farm_id", "sample_date"),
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
    sample_date: Mapped[date] = mapped_column(Date, nullable=False)
    soil_health_card_number: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ph_level: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 2), nullable=True)
    ec_ds_m: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True)
    organic_carbon_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    nitrogen_kg_ha: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2), nullable=True)
    phosphorus_kg_ha: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2), nullable=True)
    potassium_kg_ha: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2), nullable=True)
    moisture_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    micronutrients: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=True
    )
    lab_source: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommendations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    owner: Mapped["UserProfile"] = relationship(back_populates="soil_records")
    farm: Mapped["Farm"] = relationship(back_populates="soil_records")

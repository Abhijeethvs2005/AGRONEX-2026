from datetime import date
from decimal import Decimal
from typing import Optional

from sqlalchemy import CheckConstraint, Date, Index, Numeric, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MarketPriceRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Shared Karnataka APMC / mandi commodity price record."""

    __tablename__ = "market_price_records"
    __table_args__ = (
        CheckConstraint("min_price_inr >= 0", name="ck_market_min_price_non_negative"),
        CheckConstraint("max_price_inr >= min_price_inr", name="ck_market_max_gte_min"),
        CheckConstraint("modal_price_inr >= 0", name="ck_market_modal_price_non_negative"),
        UniqueConstraint(
            "state",
            "district",
            "mandi_name",
            "commodity",
            "variety",
            "price_date",
            name="uq_market_price_record",
        ),
        Index("idx_market_commodity_date", "commodity", "price_date"),
        Index("idx_market_district_mandi_date", "district", "mandi_name", "price_date"),
    )

    state: Mapped[str] = mapped_column(
        Text, nullable=False, default="Karnataka", server_default="Karnataka"
    )
    district: Mapped[str] = mapped_column(Text, nullable=False)
    mandi_name: Mapped[str] = mapped_column(Text, nullable=False)
    commodity: Mapped[str] = mapped_column(Text, nullable=False)
    variety: Mapped[str] = mapped_column(
        Text, nullable=False, default="FAQ", server_default="FAQ"
    )
    unit: Mapped[str] = mapped_column(
        Text, nullable=False, default="Quintal", server_default="Quintal"
    )
    min_price_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    max_price_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    modal_price_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    arrival_tonnes: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    price_date: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(
        Text, nullable=False, default="Agmarknet", server_default="Agmarknet"
    )

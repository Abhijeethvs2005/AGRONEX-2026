import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user_profile import UserProfile


class Expense(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Farm input or operational expense recorded by a farmer."""

    __tablename__ = "expenses"
    __table_args__ = (
        CheckConstraint("amount_inr > 0", name="ck_expenses_amount_positive"),
        CheckConstraint(
            "category IN ('seeds', 'fertilizer', 'pesticide', 'labor', 'machinery', 'irrigation', 'transport', 'other')",
            name="ck_expenses_category",
        ),
        CheckConstraint(
            "payment_mode IS NULL OR payment_mode IN ('cash', 'upi', 'bank_transfer', 'credit')",
            name="ck_expenses_payment_mode",
        ),
        Index("idx_expenses_user_id", "user_id"),
        Index("idx_expenses_farm_id", "farm_id"),
        Index("idx_expenses_crop_id", "crop_id"),
        Index("idx_expenses_user_date", "user_id", "expense_date"),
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
    category: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    payment_mode: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    owner: Mapped["UserProfile"] = relationship(back_populates="expenses")


class Income(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Harvest sale, subsidy, or farm revenue entry recorded by a farmer."""

    __tablename__ = "income"
    __table_args__ = (
        CheckConstraint("amount_inr > 0", name="ck_income_amount_positive"),
        CheckConstraint(
            "source_type IN ('crop_sale', 'subsidy', 'fpo_dividend', 'byproduct', 'other')",
            name="ck_income_source_type",
        ),
        CheckConstraint(
            "quantity_quintals IS NULL OR quantity_quintals >= 0",
            name="ck_income_quantity_non_negative",
        ),
        CheckConstraint(
            "price_per_quintal_inr IS NULL OR price_per_quintal_inr >= 0",
            name="ck_income_price_non_negative",
        ),
        Index("idx_income_user_id", "user_id"),
        Index("idx_income_farm_id", "farm_id"),
        Index("idx_income_crop_id", "crop_id"),
        Index("idx_income_user_date", "user_id", "income_date"),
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
    source_type: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    quantity_quintals: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    price_per_quintal_inr: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    amount_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    buyer_or_mandi: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    income_date: Mapped[date] = mapped_column(Date, nullable=False)

    owner: Mapped["UserProfile"] = relationship(back_populates="income_records")

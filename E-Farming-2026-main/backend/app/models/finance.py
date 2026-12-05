import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, LargeBinary, Numeric, Text, Uuid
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
            "category IN ('seeds', 'fertilizer', 'fertilizers', 'pesticide', 'pesticides', "
            "'labor', 'labour', 'machinery', 'irrigation', 'transport', 'transportation', "
            "'fuel', 'land_preparation', 'equipment_maintenance', 'electricity', 'storage', 'other')",
            name="ck_expenses_category",
        ),
        CheckConstraint(
            "season IS NULL OR season IN ('Kharif', 'Rabi', 'Summer', 'Perennial', 'Whole Year')",
            name="ck_expenses_season",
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
    title: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    season: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    payment_mode: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    receipt_filename: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    receipt_mime_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    receipt_data: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)

    owner: Mapped["UserProfile"] = relationship(back_populates="expenses")


class Income(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Harvest sale, subsidy, or farm revenue entry recorded by a farmer."""

    __tablename__ = "income"
    __table_args__ = (
        CheckConstraint("amount_inr > 0", name="ck_income_amount_positive"),
        CheckConstraint(
            "source_type IN ('crop_sale', 'harvest_income', 'subsidy', 'fpo_dividend', 'byproduct', 'other')",
            name="ck_income_source_type",
        ),
        CheckConstraint(
            "season IS NULL OR season IN ('Kharif', 'Rabi', 'Summer', 'Perennial', 'Whole Year')",
            name="ck_income_season",
        ),
        CheckConstraint(
            "quantity_quintals IS NULL OR quantity_quintals >= 0",
            name="ck_income_quantity_non_negative",
        ),
        CheckConstraint(
            "price_per_quintal_inr IS NULL OR price_per_quintal_inr >= 0",
            name="ck_income_price_non_negative",
        ),
        CheckConstraint(
            "quantity IS NULL OR quantity >= 0",
            name="ck_income_quantity_unit_non_negative",
        ),
        CheckConstraint(
            "price_per_unit_inr IS NULL OR price_per_unit_inr >= 0",
            name="ck_income_price_unit_non_negative",
        ),
        CheckConstraint(
            "unit IS NULL OR unit IN ('kg', 'quintal', 'tonne', 'bag', 'crate', 'piece', 'litre', 'dozen', 'other')",
            name="ck_income_unit",
        ),
        CheckConstraint(
            "payment_status IN ('received', 'pending', 'partial')",
            name="ck_income_payment_status",
        ),
        CheckConstraint(
            "received_amount_inr IS NULL OR (received_amount_inr >= 0 AND received_amount_inr <= amount_inr)",
            name="ck_income_received_bounds",
        ),
        CheckConstraint(
            "payment_mode IS NULL OR payment_mode IN ('cash', 'upi', 'bank_transfer', 'credit', 'cheque')",
            name="ck_income_payment_mode",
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
    crop_name_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    season: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_type: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    quantity_quintals: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    price_per_quintal_inr: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 3), nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    price_per_unit_inr: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    amount_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="received", server_default="received"
    )
    received_amount_inr: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    payment_mode: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    buyer_or_mandi: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    income_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    owner: Mapped["UserProfile"] = relationship(back_populates="income_records")


class Loan(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Agricultural loan tracked separately from farming operating income."""

    __tablename__ = "loans"
    __table_args__ = (
        CheckConstraint("principal_amount_inr > 0", name="ck_loans_principal_positive"),
        CheckConstraint(
            "interest_rate_pct >= 0 AND interest_rate_pct <= 100",
            name="ck_loans_interest_bounds",
        ),
        CheckConstraint(
            "repayment_schedule IS NULL OR repayment_schedule IN ('monthly', 'quarterly', 'seasonal', 'lump_sum', 'other')",
            name="ck_loans_schedule",
        ),
        CheckConstraint("amount_repaid_inr >= 0", name="ck_loans_repaid_non_neg"),
        CheckConstraint("interest_paid_inr >= 0", name="ck_loans_interest_paid_non_neg"),
        CheckConstraint("outstanding_principal_inr >= 0", name="ck_loans_outstanding_non_neg"),
        CheckConstraint("status IN ('active', 'closed')", name="ck_loans_status"),
        Index("idx_loans_user_id", "user_id"),
        Index("idx_loans_farm_id", "farm_id"),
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
    lender_name: Mapped[str] = mapped_column(Text, nullable=False)
    loan_purpose: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    principal_amount_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    interest_rate_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("0.00"), server_default="0"
    )
    loan_date: Mapped[date] = mapped_column(Date, nullable=False)
    repayment_schedule: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    amount_repaid_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"), server_default="0"
    )
    interest_paid_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"), server_default="0"
    )
    outstanding_principal_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="active", server_default="active"
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    owner: Mapped["UserProfile"] = relationship(back_populates="loans")
    repayments: Mapped[List["LoanRepayment"]] = relationship(
        back_populates="loan", cascade="all, delete-orphan"
    )


class LoanRepayment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Individual loan repayment record separating principal and interest."""

    __tablename__ = "loan_repayments"
    __table_args__ = (
        CheckConstraint("principal_paid_inr >= 0", name="ck_repay_principal_non_neg"),
        CheckConstraint("interest_paid_inr >= 0", name="ck_repay_interest_non_neg"),
        CheckConstraint(
            "payment_mode IS NULL OR payment_mode IN ('cash', 'upi', 'bank_transfer', 'cheque', 'other')",
            name="ck_repay_mode",
        ),
        Index("idx_loan_repayments_loan_id", "loan_id"),
        Index("idx_loan_repayments_user_id", "user_id"),
    )

    loan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("loans.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    principal_paid_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"), server_default="0"
    )
    interest_paid_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"), server_default="0"
    )
    payment_mode: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    loan: Mapped["Loan"] = relationship(back_populates="repayments")

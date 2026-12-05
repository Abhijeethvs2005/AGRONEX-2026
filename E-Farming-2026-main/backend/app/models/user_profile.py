import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, CheckConstraint, Index, Integer, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.assistant import AIConversation
    from app.models.crop import Crop
    from app.models.crop_health import CropHealthRecord
    from app.models.expert import ConsultationRequest, ExpertProfile
    from app.models.farm import Farm
    from app.models.finance import Expense, Income, Loan, LoanRepayment
    from app.models.notification import Notification
    from app.models.scheme import SchemeEligibilityCheck
    from app.models.soil import SoilRecord


class UserProfile(Base, TimestampMixin):
    """Farmer profile anchored 1:1 to Supabase Auth auth.users(id)."""

    __tablename__ = "user_profiles"
    __table_args__ = (
        CheckConstraint(
            "preferred_language IN ('en', 'hi', 'kn', 'te', 'ta', 'ml', 'mr', 'gu', 'bn', 'pa', 'or', 'as')",
            name="ck_user_profiles_preferred_language",
        ),
        CheckConstraint(
            "farming_experience_years IS NULL OR farming_experience_years >= 0",
            name="ck_user_profiles_experience_non_negative",
        ),
        CheckConstraint(
            "farmer_category IS NULL OR farmer_category IN ('marginal', 'small', 'semi_medium', 'medium', 'large')",
            name="ck_user_profiles_category",
        ),
        CheckConstraint(
            "account_role IN ('farmer', 'expert', 'admin')",
            name="ck_user_profiles_account_role",
        ),
        Index("idx_user_profiles_district_taluk", "district", "taluk"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(Text, unique=True, nullable=True)
    preferred_language: Mapped[str] = mapped_column(
        Text, nullable=False, default="en", server_default="en"
    )
    state: Mapped[str] = mapped_column(
        Text, nullable=False, default="Karnataka", server_default="Karnataka"
    )
    district: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    taluk: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    village: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    agro_climatic_zone: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    farming_experience_years: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    farmer_category: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    onboarding_completed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    account_role: Mapped[str] = mapped_column(
        Text, nullable=False, default="farmer", server_default="farmer"
    )

    farms: Mapped[List["Farm"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    crops: Mapped[List["Crop"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    soil_records: Mapped[List["SoilRecord"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    expenses: Mapped[List["Expense"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    income_records: Mapped[List["Income"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    loans: Mapped[List["Loan"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    expert_profile: Mapped[Optional["ExpertProfile"]] = relationship(
        back_populates="user",
        foreign_keys="[ExpertProfile.user_id]",
        uselist=False,
        cascade="all, delete-orphan",
    )
    consultation_requests: Mapped[List["ConsultationRequest"]] = relationship(
        back_populates="farmer", cascade="all, delete-orphan"
    )
    ai_conversations: Mapped[List["AIConversation"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    crop_health_records: Mapped[List["CropHealthRecord"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    scheme_eligibility_checks: Mapped[List["SchemeEligibilityCheck"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )

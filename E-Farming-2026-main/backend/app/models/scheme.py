import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user_profile import UserProfile


class GovernmentScheme(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Verified Central and Karnataka agricultural welfare/subsidy scheme catalog."""

    __tablename__ = "government_schemes"
    __table_args__ = (
        CheckConstraint(
            "scheme_type IN ('central', 'state')",
            name="ck_government_schemes_type",
        ),
        CheckConstraint(
            "status IN ('active', 'upcoming', 'closed', 'requires_confirmation')",
            name="ck_government_schemes_status",
        ),
        Index("idx_government_schemes_type_status", "scheme_type", "status"),
        Index("idx_government_schemes_category", "category"),
    )

    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    scheme_name: Mapped[str] = mapped_column(Text, nullable=False)
    scheme_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    scheme_type: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    crop_categories: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    farming_categories: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    landholding_categories: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    short_description: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    objectives: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    benefits: Mapped[str] = mapped_column(Text, nullable=False)
    benefit_highlights: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    eligibility_criteria: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility_rules: Mapped[Dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=dict
    )
    required_documents: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    application_process: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    application_deadline: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    official_url: Mapped[str] = mapped_column(Text, nullable=False)
    faqs: Mapped[List[Dict[str, str]]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="requires_confirmation", server_default="requires_confirmation"
    )
    status_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    eligibility_checks: Mapped[List["SchemeEligibilityCheck"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )


class SchemeEligibilityCheck(Base, UUIDPrimaryKeyMixin):
    """Saved user-isolated scheme eligibility assessment and preliminary AI guidance."""

    __tablename__ = "scheme_eligibility_checks"
    __table_args__ = (
        CheckConstraint(
            "eligibility_status IN ('likely_eligible', 'additional_info_required', 'likely_not_eligible', 'verification_required')",
            name="ck_scheme_eligibility_status",
        ),
        Index("idx_scheme_eligibility_user_id", "user_id"),
        Index("idx_scheme_eligibility_scheme_id", "scheme_id"),
        Index("idx_scheme_eligibility_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("government_schemes.id", ondelete="CASCADE"),
        nullable=False,
    )
    eligibility_status: Mapped[str] = mapped_column(Text, nullable=False)
    farmer_inputs: Mapped[Dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=dict
    )
    eligibility_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    matched_criteria: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    missing_requirements: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    ai_guidance_used: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    owner: Mapped["UserProfile"] = relationship(back_populates="scheme_eligibility_checks")
    scheme: Mapped["GovernmentScheme"] = relationship(back_populates="eligibility_checks")

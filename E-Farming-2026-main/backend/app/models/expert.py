import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user_profile import UserProfile


class ExpertProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Verified or applicant agricultural expert profile for Expert Connect."""

    __tablename__ = "expert_profiles"
    __table_args__ = (
        CheckConstraint("experience_years >= 0", name="ck_expert_experience_non_neg"),
        CheckConstraint(
            "consultation_method IN ('online', 'phone', 'field_visit', 'hybrid')",
            name="ck_expert_consult_method",
        ),
        CheckConstraint(
            "availability_status IN ('available', 'busy', 'unavailable')",
            name="ck_expert_availability",
        ),
        CheckConstraint(
            "approval_status IN ('pending', 'approved', 'rejected', 'suspended')",
            name="ck_expert_approval_status",
        ),
        Index("idx_expert_profiles_approval_avail", "approval_status", "availability_status"),
    )

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        unique=True,
        nullable=True,
    )
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    specialization: Mapped[str] = mapped_column(Text, nullable=False)
    experience_years: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    qualifications: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    qualifications_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    location: Mapped[str] = mapped_column(Text, nullable=False)
    consultation_method: Mapped[str] = mapped_column(
        Text, nullable=False, default="online", server_default="online"
    )
    availability_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="available", server_default="available"
    )
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approval_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="pending", server_default="pending"
    )
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[Optional["UserProfile"]] = relationship(
        back_populates="expert_profile",
        foreign_keys=[user_id],
    )
    assigned_requests: Mapped[List["ConsultationRequest"]] = relationship(
        back_populates="expert",
        foreign_keys="[ConsultationRequest.expert_id]",
    )


class ConsultationRequest(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Private agricultural consultation request submitted by a farmer."""

    __tablename__ = "consultation_requests"
    __table_args__ = (
        CheckConstraint(
            "preferred_method IN ('online', 'phone', 'field_visit', 'hybrid')",
            name="ck_consult_req_method",
        ),
        CheckConstraint(
            "status IN ('submitted', 'pending_assignment', 'assigned', 'in_progress', 'answered', 'closed')",
            name="ck_consult_req_status",
        ),
        Index("idx_consult_req_farmer_id", "farmer_id"),
        Index("idx_consult_req_expert_id", "expert_id"),
        Index("idx_consult_req_status", "status"),
    )

    farmer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    expert_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("expert_profiles.id", ondelete="SET NULL"),
        nullable=True,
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
    crop_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    specialization: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    problem_description: Mapped[str] = mapped_column(Text, nullable=False)
    preferred_method: Mapped[str] = mapped_column(
        Text, nullable=False, default="online", server_default="online"
    )
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="pending_assignment", server_default="pending_assignment"
    )
    attachment_filename: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attachment_mime_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attachment_data: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    farmer: Mapped["UserProfile"] = relationship(back_populates="consultation_requests")
    expert: Mapped[Optional["ExpertProfile"]] = relationship(
        back_populates="assigned_requests",
        foreign_keys=[expert_id],
    )
    responses: Mapped[List["ConsultationResponse"]] = relationship(
        back_populates="request",
        cascade="all, delete-orphan",
        order_by="ConsultationResponse.created_at",
    )


class ConsultationResponse(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Message/response on a consultation request from assigned expert, farmer, or admin."""

    __tablename__ = "consultation_responses"
    __table_args__ = (
        CheckConstraint(
            "responder_role IN ('expert', 'farmer', 'admin')",
            name="ck_consult_resp_role",
        ),
        Index("idx_consult_resp_request_id", "request_id"),
    )

    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("consultation_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    responder_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    responder_role: Mapped[str] = mapped_column(Text, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    recommendations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    request: Mapped["ConsultationRequest"] = relationship(back_populates="responses")

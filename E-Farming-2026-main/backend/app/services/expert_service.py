import io
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError, AuthorizationError, NotFoundError
from app.core.security import AuthenticatedUser
from app.models.crop import Crop
from app.models.expert import ConsultationRequest, ConsultationResponse, ExpertProfile
from app.models.farm import Farm
from app.models.user_profile import UserProfile
from app.repositories.base import UserOwnedRepository
from app.schemas.expert import (
    EXPERT_SPECIALIZATIONS,
    ConsultationListResponse,
    ConsultationReplyRequest,
    ConsultationRequestResponse,
    ConsultationResponseItem,
    ExpertAdminOverviewResponse,
    ExpertAdminRegisterRequest,
    ExpertApplyRequest,
    ExpertApprovalRequest,
    ExpertAvailabilityUpdateRequest,
    ExpertDirectoryResponse,
    ExpertIdentityResponse,
    ExpertProfileResponse,
)

MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024  # 5 MB


def _is_admin(current_user: AuthenticatedUser, db: Session, settings: Settings) -> bool:
    claims = current_user.claims or {}
    app_meta = claims.get("app_metadata") if isinstance(claims.get("app_metadata"), dict) else {}
    user_meta = claims.get("user_metadata") if isinstance(claims.get("user_metadata"), dict) else {}
    if (
        str(app_meta.get("role", "")).lower() == "admin"
        or str(user_meta.get("agronex_role", "")).lower() == "admin"
        or str(claims.get("agronex_role", "")).lower() == "admin"
    ):
        return True
    if current_user.email and any(
        e.strip().lower() == current_user.email.strip().lower() for e in settings.ADMIN_EMAILS
    ):
        return True
    profile = db.get(UserProfile, uuid.UUID(current_user.user_id))
    return bool(profile and profile.account_role == "admin")


def _get_approved_expert_for_user(user_uuid: uuid.UUID, db: Session) -> Optional[ExpertProfile]:
    return db.scalar(
        select(ExpertProfile).where(
            ExpertProfile.user_id == user_uuid,
            ExpertProfile.approval_status == "approved",
        )
    )


def _serialize_expert(ep: ExpertProfile) -> ExpertProfileResponse:
    return ExpertProfileResponse(
        id=ep.id,
        user_id=ep.user_id,
        full_name=ep.full_name,
        specialization=ep.specialization,
        experience_years=ep.experience_years,
        qualifications=ep.qualifications,
        qualifications_verified=ep.qualifications_verified,
        location=ep.location,
        consultation_method=ep.consultation_method,
        availability_status=ep.availability_status,
        bio=ep.bio,
        approval_status=ep.approval_status,
        approved_at=ep.approved_at,
        created_at=ep.created_at,
    )


def _serialize_consultations(
    rows: List[ConsultationRequest],
    db: Session,
) -> List[ConsultationRequestResponse]:
    if not rows:
        return []
    user_ids = {r.farmer_id for r in rows}
    expert_ids = {r.expert_id for r in rows if r.expert_id}
    farm_ids = {r.farm_id for r in rows if r.farm_id}
    crop_ids = {r.crop_id for r in rows if r.crop_id}
    for r in rows:
        for resp in r.responses:
            user_ids.add(resp.responder_user_id)

    profiles: Dict[uuid.UUID, str] = {}
    if user_ids:
        for p in db.scalars(select(UserProfile).where(UserProfile.id.in_(user_ids))).all():
            profiles[p.id] = p.full_name

    experts: Dict[uuid.UUID, str] = {}
    if expert_ids:
        for ep in db.scalars(select(ExpertProfile).where(ExpertProfile.id.in_(expert_ids))).all():
            experts[ep.id] = ep.full_name

    farms: Dict[uuid.UUID, str] = {}
    if farm_ids:
        for f in db.scalars(select(Farm).where(Farm.id.in_(farm_ids))).all():
            farms[f.id] = f.name

    crops: Dict[uuid.UUID, str] = {}
    if crop_ids:
        for c in db.scalars(select(Crop).where(Crop.id.in_(crop_ids))).all():
            crops[c.id] = c.crop_name

    out: List[ConsultationRequestResponse] = []
    for r in rows:
        out.append(
            ConsultationRequestResponse(
                id=r.id,
                farmer_id=r.farmer_id,
                farmer_name=profiles.get(r.farmer_id),
                expert_id=r.expert_id,
                expert_name=experts.get(r.expert_id) if r.expert_id else None,
                farm_id=r.farm_id,
                farm_name=farms.get(r.farm_id) if r.farm_id else None,
                crop_id=r.crop_id,
                crop_name=r.crop_name or (crops.get(r.crop_id) if r.crop_id else None),
                specialization=r.specialization,
                title=r.title,
                problem_description=r.problem_description,
                preferred_method=r.preferred_method,
                status=r.status,
                has_attachment=bool(r.attachment_data),
                attachment_filename=r.attachment_filename,
                assigned_at=r.assigned_at,
                closed_at=r.closed_at,
                created_at=r.created_at,
                updated_at=r.updated_at,
                responses=[
                    ConsultationResponseItem(
                        id=resp.id,
                        request_id=resp.request_id,
                        responder_user_id=resp.responder_user_id,
                        responder_name=profiles.get(resp.responder_user_id),
                        responder_role=resp.responder_role,
                        message=resp.message,
                        recommendations=resp.recommendations,
                        created_at=resp.created_at,
                    )
                    for resp in r.responses
                ],
            )
        )
    return out


def get_expert_identity(
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
) -> ExpertIdentityResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    profile = db.get(UserProfile, user_uuid)
    is_admin_user = _is_admin(current_user, db, settings)
    expert = db.scalar(select(ExpertProfile).where(ExpertProfile.user_id == user_uuid))
    is_approved_expert = bool(expert and expert.approval_status == "approved")

    role_val = "admin" if is_admin_user else ("expert" if is_approved_expert else (profile.account_role if profile else "farmer"))
    if role_val not in {"farmer", "expert", "admin"}:
        role_val = "farmer"

    return ExpertIdentityResponse(
        account_role=role_val,
        is_admin=is_admin_user,
        is_approved_expert=is_approved_expert,
        expert_profile=_serialize_expert(expert) if expert else None,
    )


def list_approved_experts(
    db: Session,
    specialization: Optional[str] = None,
    availability_status: Optional[str] = None,
    search: Optional[str] = None,
) -> ExpertDirectoryResponse:
    """List verified, admin-approved agricultural experts only (never returns fake entries)."""
    stmt = (
        select(ExpertProfile)
        .where(ExpertProfile.approval_status == "approved")
        .order_by(ExpertProfile.experience_years.desc(), ExpertProfile.created_at.desc())
    )
    rows = list(db.scalars(stmt).all())

    if specialization:
        spec_norm = specialization.strip().lower()
        rows = [r for r in rows if r.specialization.strip().lower() == spec_norm]
    if availability_status:
        rows = [r for r in rows if r.availability_status == availability_status]
    if search and search.strip():
        q = search.strip().lower()
        rows = [
            r
            for r in rows
            if q in r.full_name.lower()
            or q in r.specialization.lower()
            or q in r.location.lower()
            or q in (r.bio or "").lower()
        ]

    empty_msg = (
        None
        if rows
        else "No verified agricultural experts are currently listed. Submit a general consultation request for pending assignment, or apply as a verified specialist."
    )
    return ExpertDirectoryResponse(
        items=[_serialize_expert(r) for r in rows],
        total=len(rows),
        specializations=EXPERT_SPECIALIZATIONS,
        empty_message=empty_msg,
    )


def apply_as_expert(
    current_user: AuthenticatedUser,
    payload: ExpertApplyRequest,
    db: Session,
) -> ExpertProfileResponse:
    """Allow an authenticated specialist to submit a real profile (pending admin approval)."""
    user_uuid = uuid.UUID(current_user.user_id)
    existing = db.scalar(select(ExpertProfile).where(ExpertProfile.user_id == user_uuid))
    if existing is not None:
        raise AppError(
            "You have already submitted an expert profile.",
            status_code=409,
            code="conflict_error",
        )

    expert = ExpertProfile(
        user_id=user_uuid,
        full_name=payload.full_name,
        specialization=payload.specialization,
        experience_years=payload.experience_years,
        qualifications=payload.qualifications,
        qualifications_verified=False,
        location=payload.location,
        consultation_method=payload.consultation_method,
        availability_status="available",
        bio=payload.bio,
        approval_status="pending",
    )
    db.add(expert)
    db.commit()
    db.refresh(expert)
    return _serialize_expert(expert)


def update_my_expert_availability(
    current_user: AuthenticatedUser,
    payload: ExpertAvailabilityUpdateRequest,
    db: Session,
) -> ExpertProfileResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    expert = _get_approved_expert_for_user(user_uuid, db)
    if expert is None:
        raise AuthorizationError("Only approved agricultural experts can update availability.")
    expert.availability_status = payload.availability_status
    if payload.consultation_method is not None:
        expert.consultation_method = payload.consultation_method
    if payload.bio is not None:
        expert.bio = payload.bio
    db.commit()
    db.refresh(expert)
    return _serialize_expert(expert)


def admin_list_overview(
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
) -> ExpertAdminOverviewResponse:
    if not _is_admin(current_user, db, settings):
        raise AuthorizationError("Admin privileges required to manage experts and assignments.")
    experts = list(db.scalars(select(ExpertProfile).order_by(ExpertProfile.created_at.desc())).all())
    consults = list(db.scalars(select(ConsultationRequest).order_by(ConsultationRequest.created_at.desc())).all())
    return ExpertAdminOverviewResponse(
        experts=[_serialize_expert(e) for e in experts],
        consultations=_serialize_consultations(consults, db),
    )


def admin_register_expert(
    current_user: AuthenticatedUser,
    payload: ExpertAdminRegisterRequest,
    db: Session,
    settings: Settings,
) -> ExpertProfileResponse:
    if not _is_admin(current_user, db, settings):
        raise AuthorizationError("Admin privileges required to register verified experts.")

    target_user_id = payload.user_id
    if target_user_id is not None:
        profile = db.get(UserProfile, target_user_id)
        if profile is None:
            raise NotFoundError("Target user profile not found.")
        existing = db.scalar(select(ExpertProfile).where(ExpertProfile.user_id == target_user_id))
        if existing is not None:
            raise AppError("Target user already has an expert profile.", status_code=409, code="conflict_error")
        if profile.account_role != "admin":
            profile.account_role = "expert"

    expert = ExpertProfile(
        user_id=target_user_id,
        full_name=payload.full_name,
        specialization=payload.specialization,
        experience_years=payload.experience_years,
        qualifications=payload.qualifications,
        qualifications_verified=payload.qualifications_verified,
        location=payload.location,
        consultation_method=payload.consultation_method,
        availability_status=payload.availability_status,
        bio=payload.bio,
        approval_status="approved",
        approved_by=uuid.UUID(current_user.user_id),
        approved_at=datetime.now(timezone.utc),
    )
    db.add(expert)
    db.commit()
    db.refresh(expert)
    return _serialize_expert(expert)


def admin_update_expert_approval(
    expert_id: uuid.UUID,
    current_user: AuthenticatedUser,
    payload: ExpertApprovalRequest,
    db: Session,
    settings: Settings,
) -> ExpertProfileResponse:
    if not _is_admin(current_user, db, settings):
        raise AuthorizationError("Admin privileges required to approve or suspend experts.")

    expert = db.get(ExpertProfile, expert_id)
    if expert is None:
        raise NotFoundError("Expert profile not found.")

    expert.approval_status = payload.approval_status
    if payload.qualifications_verified is not None:
        expert.qualifications_verified = payload.qualifications_verified

    if payload.approval_status == "approved":
        expert.approved_by = uuid.UUID(current_user.user_id)
        expert.approved_at = datetime.now(timezone.utc)
        if expert.user_id is not None:
            prof = db.get(UserProfile, expert.user_id)
            if prof and prof.account_role != "admin":
                prof.account_role = "expert"

    db.commit()
    db.refresh(expert)
    return _serialize_expert(expert)


def create_consultation_request(
    current_user: AuthenticatedUser,
    db: Session,
    specialization: str,
    title: str,
    problem_description: str,
    preferred_method: str = "online",
    expert_id: Optional[uuid.UUID] = None,
    farm_id: Optional[uuid.UUID] = None,
    crop_id: Optional[uuid.UUID] = None,
    crop_name: Optional[str] = None,
    attachment_filename: Optional[str] = None,
    attachment_bytes: Optional[bytes] = None,
) -> ConsultationRequestResponse:
    user_uuid = uuid.UUID(current_user.user_id)

    cleaned_title = title.strip()
    cleaned_desc = problem_description.strip()
    cleaned_spec = specialization.strip()
    if len(cleaned_title) < 3 or len(cleaned_desc) < 5 or len(cleaned_spec) < 2:
        raise AppError(
            "Provide specialization, title (min 3 chars), and problem description (min 5 chars).",
            status_code=422,
            code="validation_error",
        )
    if preferred_method not in {"online", "phone", "field_visit", "hybrid"}:
        raise AppError("Invalid consultation method", status_code=422, code="validation_error")

    resolved_crop_name = crop_name.strip() if crop_name and crop_name.strip() else None
    if farm_id is not None:
        UserOwnedRepository(Farm, db).get_owned_or_raise(farm_id, user_uuid)
    if crop_id is not None:
        crop = UserOwnedRepository(Crop, db).get_owned_or_raise(crop_id, user_uuid)
        if not resolved_crop_name:
            resolved_crop_name = crop.crop_name

    req_status = "pending_assignment"
    assigned_at: Optional[datetime] = None
    if expert_id is not None:
        expert = db.get(ExpertProfile, expert_id)
        if expert is None or expert.approval_status != "approved":
            raise AppError("Selected agricultural expert is not available/verified.", status_code=422, code="validation_error")
        if expert.availability_status == "unavailable":
            raise AppError("Selected expert is currently unavailable.", status_code=422, code="validation_error")
        req_status = "assigned"
        assigned_at = datetime.now(timezone.utc)

    att_mime: Optional[str] = None
    att_name: Optional[str] = None
    att_data: Optional[bytes] = None
    if attachment_bytes:
        if len(attachment_bytes) > MAX_ATTACHMENT_BYTES:
            raise AppError("Uploaded image exceeds 5 MB maximum limit", status_code=422, code="validation_error")
        try:
            with Image.open(io.BytesIO(attachment_bytes)) as img:
                fmt = (img.format or "").upper()
                img.verify()
            if fmt not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Unsupported format")
            att_mime = f"image/{fmt.lower()}"
            att_name = Path(attachment_filename or "crop_photo.jpg").name[:120]
            att_data = attachment_bytes
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise AppError(
                "Uploaded consultation photo must be a valid JPEG, PNG, or WEBP image",
                status_code=422,
                code="validation_error",
            ) from exc

    req = ConsultationRequest(
        farmer_id=user_uuid,
        expert_id=expert_id,
        farm_id=farm_id,
        crop_id=crop_id,
        crop_name=resolved_crop_name,
        specialization=cleaned_spec,
        title=cleaned_title,
        problem_description=cleaned_desc,
        preferred_method=preferred_method,
        status=req_status,
        attachment_filename=att_name,
        attachment_mime_type=att_mime,
        attachment_data=att_data,
        assigned_at=assigned_at,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return _serialize_consultations([req], db)[0]


def list_my_consultations(
    current_user: AuthenticatedUser,
    db: Session,
) -> ConsultationListResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    stmt = (
        select(ConsultationRequest)
        .where(ConsultationRequest.farmer_id == user_uuid)
        .order_by(ConsultationRequest.created_at.desc())
    )
    rows = list(db.scalars(stmt).all())
    items = _serialize_consultations(rows, db)
    return ConsultationListResponse(items=items, total=len(items))


def list_expert_assigned_consultations(
    current_user: AuthenticatedUser,
    db: Session,
) -> ConsultationListResponse:
    user_uuid = uuid.UUID(current_user.user_id)
    expert = _get_approved_expert_for_user(user_uuid, db)
    if expert is None:
        raise AuthorizationError("Only approved experts can view assigned consultations.")
    stmt = (
        select(ConsultationRequest)
        .where(ConsultationRequest.expert_id == expert.id)
        .order_by(ConsultationRequest.created_at.desc())
    )
    rows = list(db.scalars(stmt).all())
    items = _serialize_consultations(rows, db)
    return ConsultationListResponse(items=items, total=len(items))


def _authorize_consultation_access(
    request_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
) -> Tuple[ConsultationRequest, str]:
    req = db.get(ConsultationRequest, request_id)
    if req is None:
        raise NotFoundError("Consultation request not found.")
    user_uuid = uuid.UUID(current_user.user_id)
    if req.farmer_id == user_uuid:
        return req, "farmer"
    expert = _get_approved_expert_for_user(user_uuid, db)
    if expert is not None and req.expert_id == expert.id:
        return req, "expert"
    if _is_admin(current_user, db, settings):
        return req, "admin"
    raise AuthorizationError("You do not have permission to access this consultation request.")


def get_consultation_detail(
    request_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
) -> ConsultationRequestResponse:
    req, _ = _authorize_consultation_access(request_id, current_user, db, settings)
    return _serialize_consultations([req], db)[0]


def get_consultation_attachment(
    request_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
) -> Tuple[str, str, bytes]:
    req, _ = _authorize_consultation_access(request_id, current_user, db, settings)
    if not req.attachment_data or not req.attachment_mime_type:
        raise NotFoundError("No image attachment found for this consultation request.")
    return (
        req.attachment_filename or "crop_photo.jpg",
        req.attachment_mime_type,
        req.attachment_data,
    )


def admin_assign_consultation(
    request_id: uuid.UUID,
    expert_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
) -> ConsultationRequestResponse:
    if not _is_admin(current_user, db, settings):
        raise AuthorizationError("Admin privileges required to assign consultation requests.")
    req = db.get(ConsultationRequest, request_id)
    if req is None:
        raise NotFoundError("Consultation request not found.")
    expert = db.get(ExpertProfile, expert_id)
    if expert is None or expert.approval_status != "approved":
        raise AppError("Target expert is not approved or does not exist.", status_code=422, code="validation_error")

    req.expert_id = expert.id
    if req.status in {"submitted", "pending_assignment"}:
        req.status = "assigned"
    req.assigned_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(req)
    return _serialize_consultations([req], db)[0]


def update_consultation_status(
    request_id: uuid.UUID,
    new_status: str,
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
) -> ConsultationRequestResponse:
    req, actor_role = _authorize_consultation_access(request_id, current_user, db, settings)
    if actor_role == "farmer" and new_status != "closed":
        raise AuthorizationError("Farmers can only close their own consultation requests.")
    req.status = new_status
    if new_status == "closed":
        req.closed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(req)
    return _serialize_consultations([req], db)[0]


def post_consultation_reply(
    request_id: uuid.UUID,
    payload: ConsultationReplyRequest,
    current_user: AuthenticatedUser,
    db: Session,
    settings: Settings,
) -> ConsultationRequestResponse:
    req, actor_role = _authorize_consultation_access(request_id, current_user, db, settings)
    user_uuid = uuid.UUID(current_user.user_id)

    reply = ConsultationResponse(
        request_id=req.id,
        responder_user_id=user_uuid,
        responder_role=actor_role,
        message=payload.message,
        recommendations=payload.recommendations,
    )
    db.add(reply)

    if payload.next_status is not None:
        if actor_role == "farmer" and payload.next_status != "closed":
            raise AuthorizationError("Farmers cannot mark consultations as answered or in progress.")
        req.status = payload.next_status
        if payload.next_status == "closed":
            req.closed_at = datetime.now(timezone.utc)
    elif actor_role in {"expert", "admin"} and req.status in {"submitted", "pending_assignment", "assigned", "in_progress"}:
        req.status = "answered"

    db.commit()
    db.refresh(req)
    return _serialize_consultations([req], db)[0]

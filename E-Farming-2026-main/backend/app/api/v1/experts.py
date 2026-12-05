from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.expert import (
    ConsultationAssignRequest,
    ConsultationListResponse,
    ConsultationReplyRequest,
    ConsultationRequestResponse,
    ConsultationStatusUpdateRequest,
    ExpertAdminOverviewResponse,
    ExpertAdminRegisterRequest,
    ExpertApplyRequest,
    ExpertApprovalRequest,
    ExpertAvailabilityUpdateRequest,
    ExpertDirectoryResponse,
    ExpertIdentityResponse,
    ExpertProfileResponse,
)
from app.services.expert_service import (
    admin_assign_consultation,
    admin_list_overview,
    admin_register_expert,
    admin_update_expert_approval,
    apply_as_expert,
    create_consultation_request,
    get_consultation_attachment,
    get_consultation_detail,
    get_expert_identity,
    list_approved_experts,
    list_expert_assigned_consultations,
    list_my_consultations,
    post_consultation_reply,
    update_consultation_status,
    update_my_expert_availability,
)

router = APIRouter(prefix="/experts", tags=["experts"])


@router.get(
    "",
    response_model=ExpertDirectoryResponse,
    summary="Browse Verified Agricultural Experts",
)
def browse_experts(
    specialization: Optional[str] = Query(default=None),
    availability_status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> ExpertDirectoryResponse:
    """List verified, admin-approved agricultural experts honestly."""
    return list_approved_experts(
        db=db,
        specialization=specialization,
        availability_status=availability_status,
        search=search,
    )


@router.get(
    "/me",
    response_model=ExpertIdentityResponse,
    responses={401: {"model": ErrorResponse}},
    summary="Get Current User's Expert Connect Role & Profile",
)
def read_expert_identity(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ExpertIdentityResponse:
    return get_expert_identity(current_user=current_user, db=db, settings=settings)


@router.post(
    "/apply",
    response_model=ExpertProfileResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
    summary="Apply as an Agricultural Expert (Pending Admin Approval)",
)
def submit_expert_application(
    payload: ExpertApplyRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpertProfileResponse:
    return apply_as_expert(current_user=current_user, payload=payload, db=db)


@router.patch(
    "/me/availability",
    response_model=ExpertProfileResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Update Own Availability (Approved Experts)",
)
def patch_expert_availability(
    payload: ExpertAvailabilityUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpertProfileResponse:
    return update_my_expert_availability(current_user=current_user, payload=payload, db=db)


@router.get(
    "/consultations",
    response_model=ConsultationListResponse,
    responses={401: {"model": ErrorResponse}},
    summary="List Authenticated Farmer's Private Consultation Requests",
)
def list_farmer_consultations(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsultationListResponse:
    return list_my_consultations(current_user=current_user, db=db)


@router.post(
    "/consultations",
    response_model=ConsultationRequestResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Submit Agricultural Consultation Request (with optional leaf photo)",
)
async def submit_consultation(
    specialization: str = Form(..., min_length=2, max_length=100),
    title: str = Form(..., min_length=3, max_length=180),
    problem_description: str = Form(..., min_length=5, max_length=3000),
    preferred_method: str = Form(default="online"),
    expert_id: Optional[UUID] = Form(default=None),
    farm_id: Optional[UUID] = Form(default=None),
    crop_id: Optional[UUID] = Form(default=None),
    crop_name: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsultationRequestResponse:
    raw_bytes = await file.read(5 * 1024 * 1024 + 1) if file is not None else None
    return await run_in_threadpool(
        create_consultation_request,
        current_user=current_user,
        db=db,
        specialization=specialization,
        title=title,
        problem_description=problem_description,
        preferred_method=preferred_method,
        expert_id=expert_id,
        farm_id=farm_id,
        crop_id=crop_id,
        crop_name=crop_name,
        attachment_filename=file.filename if file is not None else None,
        attachment_bytes=raw_bytes,
    )


@router.get(
    "/assigned",
    response_model=ConsultationListResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="List Consultations Assigned to Approved Expert",
)
def list_assigned_to_expert(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsultationListResponse:
    return list_expert_assigned_consultations(current_user=current_user, db=db)


@router.get(
    "/consultations/{request_id}",
    response_model=ConsultationRequestResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Get Consultation Detail & Response Thread",
)
def read_consultation_detail(
    request_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ConsultationRequestResponse:
    return get_consultation_detail(request_id=request_id, current_user=current_user, db=db, settings=settings)


@router.get(
    "/consultations/{request_id}/attachment",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="View Uploaded Crop/Leaf Image Attachment for Authorized Participants",
)
def download_consultation_attachment(
    request_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    filename, mime_type, data = get_consultation_attachment(
        request_id=request_id, current_user=current_user, db=db, settings=settings
    )
    return Response(
        content=data,
        media_type=mime_type,
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.post(
    "/consultations/{request_id}/respond",
    response_model=ConsultationRequestResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Post Expert or Farmer Response on Consultation",
)
def respond_to_consultation(
    request_id: UUID,
    payload: ConsultationReplyRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ConsultationRequestResponse:
    return post_consultation_reply(
        request_id=request_id, payload=payload, current_user=current_user, db=db, settings=settings
    )


@router.patch(
    "/consultations/{request_id}/status",
    response_model=ConsultationRequestResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Update Consultation Status",
)
def patch_consultation_status(
    request_id: UUID,
    payload: ConsultationStatusUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ConsultationRequestResponse:
    return update_consultation_status(
        request_id=request_id,
        new_status=payload.status,
        current_user=current_user,
        db=db,
        settings=settings,
    )


# ---------------------------------------------------------------------------
# Admin Endpoints (require admin role)
# ---------------------------------------------------------------------------
@router.get(
    "/admin/overview",
    response_model=ExpertAdminOverviewResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Admin Overview of Experts & Consultation Queue",
)
def admin_overview(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ExpertAdminOverviewResponse:
    return admin_list_overview(current_user=current_user, db=db, settings=settings)


@router.post(
    "/admin/register",
    response_model=ExpertProfileResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
    summary="Admin Register & Verify Agricultural Expert",
)
def register_expert_by_admin(
    payload: ExpertAdminRegisterRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ExpertProfileResponse:
    return admin_register_expert(current_user=current_user, payload=payload, db=db, settings=settings)


@router.patch(
    "/admin/{expert_id}/approval",
    response_model=ExpertProfileResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Admin Approve, Reject, or Suspend Expert Application",
)
def approve_or_reject_expert(
    expert_id: UUID,
    payload: ExpertApprovalRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ExpertProfileResponse:
    return admin_update_expert_approval(
        expert_id=expert_id, current_user=current_user, payload=payload, db=db, settings=settings
    )


@router.patch(
    "/admin/consultations/{request_id}/assign",
    response_model=ConsultationRequestResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Admin Assign Consultation Request to Approved Expert",
)
def assign_consultation_by_admin(
    request_id: UUID,
    payload: ConsultationAssignRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ConsultationRequestResponse:
    return admin_assign_consultation(
        request_id=request_id,
        expert_id=payload.expert_id,
        current_user=current_user,
        db=db,
        settings=settings,
    )

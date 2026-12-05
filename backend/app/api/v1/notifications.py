from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.notification import (
    NotificationCategory,
    NotificationItem,
    NotificationListResponse,
)
from app.services.notification_service import (
    list_notifications_for_user,
    mark_all_notifications_read_for_user,
    mark_notification_read_for_user,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get(
    "",
    response_model=NotificationListResponse,
    responses={401: {"model": ErrorResponse}},
    summary="List Farmer Notifications & Reminders",
)
def list_notifications(
    category: Optional[NotificationCategory] = Query(default=None),
    is_read: Optional[bool] = Query(default=None),
    include_dynamic: bool = Query(default=True),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationListResponse:
    """Return persisted account notifications plus live crop planner, weather, and market alerts."""
    return list_notifications_for_user(
        current_user=current_user,
        db=db,
        category=category,
        is_read=is_read,
        include_dynamic=include_dynamic,
        offset=offset,
        limit=limit,
    )


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationItem,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Mark Notification as Read",
)
def mark_notification_read(
    notification_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationItem:
    """Mark a persisted farmer notification as read."""
    return mark_notification_read_for_user(
        notification_id=notification_id,
        current_user=current_user,
        db=db,
    )


@router.post(
    "/mark-all-read",
    responses={401: {"model": ErrorResponse}},
    summary="Mark All Persisted Notifications as Read",
)
def mark_all_notifications_read(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Mark all unread persisted notifications belonging to the farmer as read."""
    updated = mark_all_notifications_read_for_user(current_user=current_user, db=db)
    return {"updated_count": updated}

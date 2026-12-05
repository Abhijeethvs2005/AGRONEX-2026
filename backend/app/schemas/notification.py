from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel

NotificationCategory = Literal["weather", "pest", "market", "activity", "scheme", "system"]
NotificationSeverity = Literal["info", "warning", "alert"]
NotificationSourceType = Literal[
    "persisted",
    "crop_planner",
    "weather_cache",
    "market_records",
    "account",
]


class NotificationItem(BaseModel):
    """Unified farmer notification item (persisted or live-derived)."""

    id: str
    farm_id: Optional[str] = None
    category: NotificationCategory
    severity: NotificationSeverity
    title: str
    message: str
    is_read: bool = False
    read_at: Optional[datetime] = None
    source_type: NotificationSourceType = "persisted"
    action_path: Optional[str] = None
    created_at: datetime


class NotificationListResponse(BaseModel):
    """List of farmer-owned notifications and unread count."""

    items: List[NotificationItem]
    unread_count: int
    total: int

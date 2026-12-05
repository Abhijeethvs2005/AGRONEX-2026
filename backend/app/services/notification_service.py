import uuid
from datetime import date, datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import AuthenticatedUser
from app.models.crop import Crop, CropActivity
from app.models.farm import Farm
from app.models.market import MarketPriceRecord
from app.models.notification import Notification
from app.models.user_profile import UserProfile
from app.repositories.base import UserOwnedRepository
from app.schemas.weather import DailyForecastItem
from app.schemas.notification import NotificationItem, NotificationListResponse
from app.services.weather_action_engine import derive_weather_alerts
from app.services.weather_provider import decode_wmo_code, weather_cache


def list_notifications_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    category: Optional[str] = None,
    is_read: Optional[bool] = None,
    include_dynamic: bool = True,
    offset: int = 0,
    limit: int = 50,
) -> NotificationListResponse:
    """Aggregate farmer-owned persisted notifications with live Crop Planner, Weather & Market alerts."""
    user_uuid = uuid.UUID(current_user.user_id)
    now = datetime.now(timezone.utc)
    today = date.today()
    items: List[NotificationItem] = []

    # 1. Persisted notifications strictly owned by user_uuid
    persisted = list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == user_uuid)
            .order_by(Notification.created_at.desc())
        ).all()
    )
    for row in persisted:
        items.append(
            NotificationItem(
                id=str(row.id),
                farm_id=str(row.farm_id) if row.farm_id else None,
                category=row.category,
                severity=row.severity,
                title=row.title,
                message=row.message,
                is_read=row.is_read,
                read_at=row.read_at,
                source_type="persisted",
                created_at=row.created_at,
            )
        )

    if include_dynamic:
        # 2. Account notifications
        profile = db.get(UserProfile, user_uuid)
        if profile is not None and not profile.onboarding_completed:
            items.append(
                NotificationItem(
                    id="account-onboarding-incomplete",
                    category="system",
                    severity="info",
                    title="Complete Farmer Onboarding",
                    message="Finish your Karnataka district, farming experience, and farm details to personalize advisories.",
                    is_read=False,
                    source_type="account",
                    action_path="/onboarding",
                    created_at=now,
                )
            )

        # 3. Upcoming farming activities & Crop Planner reminders (due within 7 days or overdue)
        cutoff = today + timedelta(days=7)
        upcoming_acts = list(
            db.scalars(
                select(CropActivity)
                .options(joinedload(CropActivity.crop))
                .where(
                    CropActivity.user_id == user_uuid,
                    CropActivity.status.in_(["scheduled", "in_progress"]),
                    CropActivity.scheduled_date <= cutoff,
                )
                .order_by(CropActivity.scheduled_date.asc())
                .limit(15)
            ).all()
        )
        for act in upcoming_acts:
            crop_label = act.crop.crop_name if act.crop else "Crop"
            if act.scheduled_date < today:
                sev = "alert"
                prefix = "Overdue Task"
            elif act.scheduled_date == today:
                sev = "warning"
                prefix = "Due Today"
            else:
                sev = "info"
                prefix = "Upcoming Activity"

            items.append(
                NotificationItem(
                    id=f"activity-{act.id}",
                    farm_id=str(act.crop.farm_id) if act.crop else None,
                    category="activity",
                    severity=sev,
                    title=f"{prefix}: {act.title}",
                    message=f"{crop_label} ({act.activity_type}) scheduled for {act.scheduled_date}.",
                    is_read=False,
                    source_type="crop_planner",
                    action_path="/crop-planner",
                    created_at=act.updated_at,
                )
            )

        # 4. Weather-related alerts from cached Open-Meteo forecasts (never fabricated)
        farms = list(
            db.scalars(select(Farm).where(Farm.user_id == user_uuid).order_by(Farm.created_at.desc())).all()
        )
        for farm in farms:
            if farm.latitude is None or farm.longitude is None:
                continue
            cache_key = f"wx:{float(farm.latitude):.4f}:{float(farm.longitude):.4f}:7"
            cached_entry = weather_cache.get(cache_key)
            if cached_entry is None:
                continue
            payload_wx, fetched_at_wx = cached_entry
            daily = payload_wx.get("daily") or {}
            dates = daily.get("time") or []
            forecast_days = [
                DailyForecastItem(
                    forecast_date=date.fromisoformat(d),
                    temp_min_c=(daily.get("temperature_2m_min") or [None])[i] if i < len(daily.get("temperature_2m_min") or []) else None,
                    temp_max_c=(daily.get("temperature_2m_max") or [None])[i] if i < len(daily.get("temperature_2m_max") or []) else None,
                    humidity_mean_pct=(daily.get("relative_humidity_2m_mean") or [None])[i] if i < len(daily.get("relative_humidity_2m_mean") or []) else None,
                    precipitation_mm=(daily.get("precipitation_sum") or [None])[i] if i < len(daily.get("precipitation_sum") or []) else None,
                    precipitation_probability_pct=(daily.get("precipitation_probability_max") or [None])[i] if i < len(daily.get("precipitation_probability_max") or []) else None,
                    wind_speed_max_kph=(daily.get("wind_speed_10m_max") or [None])[i] if i < len(daily.get("wind_speed_10m_max") or []) else None,
                    condition=decode_wmo_code((daily.get("weather_code") or [None])[i] if i < len(daily.get("weather_code") or []) else None),
                )
                for i, d in enumerate(dates)
            ]
            for alert in derive_weather_alerts(None, forecast_days):
                items.append(
                    NotificationItem(
                        id=f"wx-{farm.id}-{alert.code}-{alert.effective_date}",
                        farm_id=str(farm.id),
                        category="weather",
                        severity="alert" if alert.severity == "severe" else alert.severity,
                        title=f"{alert.title} ({farm.name})",
                        message=alert.description,
                        is_read=False,
                        source_type="weather_cache",
                        action_path="/weather",
                        created_at=fetched_at_wx,
                    )
                )

        # 5. Market price alerts when supported (from stored market_price_records for user's crops)
        crop_names = list({c.crop_name for c in db.scalars(select(Crop).where(Crop.user_id == user_uuid)).all()})
        if crop_names:
            recent_cutoff = today - timedelta(days=7)
            market_rows = list(
                db.scalars(
                    select(MarketPriceRecord)
                    .where(
                        MarketPriceRecord.commodity.in_(crop_names),
                        MarketPriceRecord.price_date >= recent_cutoff,
                    )
                    .order_by(MarketPriceRecord.price_date.desc())
                    .limit(5)
                ).all()
            )
            for m in market_rows:
                items.append(
                    NotificationItem(
                        id=f"mkt-{m.id}",
                        category="market",
                        severity="info",
                        title=f"{m.commodity} Price Update — {m.mandi_name}",
                        message=f"Modal price ₹{m.modal_price_inr}/{m.unit} recorded on {m.price_date} ({m.source}).",
                        is_read=False,
                        source_type="market_records",
                        action_path="/market",
                        created_at=m.updated_at,
                    )
                )

    if category:
        items = [i for i in items if i.category == category]
    if is_read is not None:
        items = [i for i in items if i.is_read == is_read]

    items.sort(
        key=lambda i: (
            i.created_at.replace(tzinfo=timezone.utc)
            if i.created_at.tzinfo is None
            else i.created_at.astimezone(timezone.utc)
        ),
        reverse=True,
    )
    unread_count = sum(1 for i in items if not i.is_read)
    paged = items[offset : offset + limit]
    return NotificationListResponse(items=paged, unread_count=unread_count, total=len(items))


def mark_notification_read_for_user(
    notification_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> NotificationItem:
    """Mark a persisted notification as read after verifying ownership."""
    user_uuid = uuid.UUID(current_user.user_id)
    row = UserOwnedRepository(Notification, db).get_owned_or_raise(notification_id, user_uuid)
    if not row.is_read:
        row.is_read = True
        row.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(row)
    return NotificationItem(
        id=str(row.id),
        farm_id=str(row.farm_id) if row.farm_id else None,
        category=row.category,
        severity=row.severity,
        title=row.title,
        message=row.message,
        is_read=row.is_read,
        read_at=row.read_at,
        source_type="persisted",
        created_at=row.created_at,
    )


def mark_all_notifications_read_for_user(
    current_user: AuthenticatedUser,
    db: Session,
) -> int:
    """Mark all persisted unread notifications for the authenticated farmer as read."""
    user_uuid = uuid.UUID(current_user.user_id)
    now = datetime.now(timezone.utc)
    unread = list(
        db.scalars(
            select(Notification).where(
                Notification.user_id == user_uuid,
                Notification.is_read == False,  # noqa: E712
            )
        ).all()
    )
    for row in unread:
        row.is_read = True
        row.read_at = now
    db.commit()
    return len(unread)

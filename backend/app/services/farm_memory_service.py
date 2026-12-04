import uuid
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.crop import Crop, CropActivity
from app.models.farm import Farm
from app.models.finance import Expense, Income
from app.models.market import MarketPriceRecord
from app.models.soil import SoilRecord
from app.models.user_profile import UserProfile
from app.repositories.base import UserOwnedRepository
from app.services.weather_provider import weather_cache


def build_authorized_farm_memory(
    user_uuid: uuid.UUID,
    db: Session,
    settings: Settings,
    farm_id: Optional[uuid.UUID] = None,
) -> Dict[str, Any]:
    """Assemble strictly user-isolated farm context for RAG prompt grounding."""
    if farm_id is not None:
        UserOwnedRepository(Farm, db).get_owned_or_raise(farm_id, user_uuid)

    profile = db.get(UserProfile, user_uuid)
    farms = list(
        db.scalars(
            select(Farm).where(Farm.user_id == user_uuid).order_by(Farm.created_at.desc())
        ).all()
    )
    if farm_id is not None:
        farms = [f for f in farms if f.id == farm_id] + [f for f in farms if f.id != farm_id]

    crops = list(
        db.scalars(
            select(Crop).where(Crop.user_id == user_uuid).order_by(Crop.sowing_date.desc()).limit(20)
        ).all()
    )
    soil_records = list(
        db.scalars(
            select(SoilRecord)
            .where(SoilRecord.user_id == user_uuid)
            .order_by(SoilRecord.sample_date.desc())
            .limit(5)
        ).all()
    )
    activities = list(
        db.scalars(
            select(CropActivity)
            .where(CropActivity.user_id == user_uuid)
            .order_by(CropActivity.scheduled_date.desc())
            .limit(10)
        ).all()
    )

    total_expenses = db.scalar(
        select(func.coalesce(func.sum(Expense.amount_inr), 0)).where(Expense.user_id == user_uuid)
    ) or Decimal("0")
    total_income = db.scalar(
        select(func.coalesce(func.sum(Income.amount_inr), 0)).where(Income.user_id == user_uuid)
    ) or Decimal("0")

    crop_names = list({c.crop_name for c in crops if c.crop_name})
    market_rows: List[MarketPriceRecord] = []
    if crop_names:
        market_rows = list(
            db.scalars(
                select(MarketPriceRecord)
                .where(MarketPriceRecord.commodity.in_(crop_names))
                .order_by(MarketPriceRecord.price_date.desc())
                .limit(5)
            ).all()
        )

    cached_weather = None
    if farms and farms[0].latitude is not None and farms[0].longitude is not None:
        wx_key = f"wx:{float(farms[0].latitude):.4f}:{float(farms[0].longitude):.4f}:7"
        cached_entry = weather_cache.get(wx_key)
        if cached_entry is not None:
            payload_wx, fetched_at_wx = cached_entry
            cached_weather = {
                "status": "cached_open_meteo",
                "provider": "Open-Meteo",
                "fetched_at": fetched_at_wx.isoformat(),
                "current": payload_wx.get("current"),
            }

    context_gaps: List[str] = []
    if not farms:
        context_gaps.append("no_registered_farms")
    if not crops:
        context_gaps.append("no_registered_crops")
    if not soil_records:
        context_gaps.append("no_soil_records")
    if cached_weather is None:
        context_gaps.append("weather_unavailable")
    if not market_rows:
        context_gaps.append("market_prices_unavailable")

    return {
        "farmer_profile": (
            {
                "full_name": profile.full_name,
                "state": profile.state,
                "district": profile.district,
                "taluk": profile.taluk,
                "village": profile.village,
                "preferred_language": profile.preferred_language,
                "farming_experience_years": profile.farming_experience_years,
                "farmer_category": profile.farmer_category,
            }
            if profile
            else None
        ),
        "farms": [
            {
                "id": str(f.id),
                "name": f.name,
                "district": f.district,
                "taluk": f.taluk,
                "land_area": float(f.land_area),
                "area_unit": f.area_unit,
                "area_acres": float(f.area_acres),
                "soil_type": f.soil_type,
                "irrigation_type": f.irrigation_type,
            }
            for f in farms
        ],
        "crops": [
            {
                "crop_name": c.crop_name,
                "variety": c.variety,
                "season": c.season,
                "sowing_date": str(c.sowing_date),
                "growth_stage": c.growth_stage,
                "status": c.status,
                "planted_area_acres": float(c.planted_area_acres),
            }
            for c in crops
        ],
        "soil_records": (
            [
                {
                    "sample_date": str(s.sample_date),
                    "ph_level": float(s.ph_level) if s.ph_level is not None else None,
                    "organic_carbon_pct": (
                        float(s.organic_carbon_pct) if s.organic_carbon_pct is not None else None
                    ),
                    "nitrogen_kg_ha": float(s.nitrogen_kg_ha) if s.nitrogen_kg_ha is not None else None,
                    "phosphorus_kg_ha": (
                        float(s.phosphorus_kg_ha) if s.phosphorus_kg_ha is not None else None
                    ),
                    "potassium_kg_ha": float(s.potassium_kg_ha) if s.potassium_kg_ha is not None else None,
                    "lab_source": s.lab_source,
                }
                for s in soil_records
            ]
            if soil_records
            else {"status": "unavailable", "note": "No soil test records saved yet."}
        ),
        "recent_and_upcoming_activities": [
            {
                "activity_type": a.activity_type,
                "title": a.title,
                "scheduled_date": str(a.scheduled_date),
                "status": a.status,
            }
            for a in activities
        ],
        "finance_summary": {
            "total_recorded_expenses_inr": float(total_expenses),
            "total_recorded_income_inr": float(total_income),
        },
        "weather_feed": cached_weather
        or {
            "status": "unavailable",
            "note": "Live weather forecast data is not cached for this farm yet. Do not invent weather data.",
        },
        "market_prices": (
            [
                {
                    "mandi_name": m.mandi_name,
                    "district": m.district,
                    "commodity": m.commodity,
                    "modal_price_inr": float(m.modal_price_inr),
                    "price_date": str(m.price_date),
                }
                for m in market_rows
            ]
            if market_rows
            else {
                "status": "unavailable",
                "note": "No verified APMC market price records available. Do not invent market prices.",
            }
        ),
        "context_gaps": context_gaps,
        "crop_hints": crop_names,
    }

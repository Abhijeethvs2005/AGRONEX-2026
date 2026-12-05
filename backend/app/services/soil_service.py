import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import AuthenticatedUser
from app.core.soil_reference import (
    SHC_DOSAGE_DISCLAIMER,
    SHC_REFERENCE_TABLE,
    SHC_SOURCE_ATTRIBUTION,
    interpret_soil_record,
)
from app.models.farm import Farm
from app.models.soil import SoilRecord
from app.repositories.base import UserOwnedRepository
from app.schemas.soil import (
    SoilParameterInterpretation,
    SoilRecordCreateRequest,
    SoilRecordResponse,
    SoilReferenceGuideResponse,
    SoilReferenceRow,
)


def get_soil_reference_guide() -> SoilReferenceGuideResponse:
    """Return official Soil Health Card reference ranges and disclaimer."""
    return SoilReferenceGuideResponse(
        source_attribution=SHC_SOURCE_ATTRIBUTION,
        dosage_disclaimer=SHC_DOSAGE_DISCLAIMER,
        rows=[SoilReferenceRow(**row) for row in SHC_REFERENCE_TABLE],
    )


def _serialize_soil_record(record: SoilRecord) -> SoilRecordResponse:
    interpretations = interpret_soil_record(
        ph_level=float(record.ph_level) if record.ph_level is not None else None,
        ec_ds_m=float(record.ec_ds_m) if record.ec_ds_m is not None else None,
        organic_carbon_pct=(
            float(record.organic_carbon_pct) if record.organic_carbon_pct is not None else None
        ),
        nitrogen_kg_ha=float(record.nitrogen_kg_ha) if record.nitrogen_kg_ha is not None else None,
        phosphorus_kg_ha=(
            float(record.phosphorus_kg_ha) if record.phosphorus_kg_ha is not None else None
        ),
        potassium_kg_ha=float(record.potassium_kg_ha) if record.potassium_kg_ha is not None else None,
        micronutrients=record.micronutrients,
    )
    return SoilRecordResponse(
        id=record.id,
        user_id=record.user_id,
        farm_id=record.farm_id,
        farm_name=record.farm.name if record.farm else None,
        sample_date=record.sample_date,
        soil_health_card_number=record.soil_health_card_number,
        ph_level=record.ph_level,
        ec_ds_m=record.ec_ds_m,
        organic_carbon_pct=record.organic_carbon_pct,
        nitrogen_kg_ha=record.nitrogen_kg_ha,
        phosphorus_kg_ha=record.phosphorus_kg_ha,
        potassium_kg_ha=record.potassium_kg_ha,
        moisture_pct=record.moisture_pct,
        micronutrients=record.micronutrients,
        lab_source=record.lab_source,
        recommendations=record.recommendations,
        interpretations=[SoilParameterInterpretation(**item) for item in interpretations],
        source_attribution=SHC_SOURCE_ATTRIBUTION,
        dosage_disclaimer=SHC_DOSAGE_DISCLAIMER,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def list_soil_records_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    farm_id: Optional[uuid.UUID] = None,
    offset: int = 0,
    limit: int = 50,
) -> List[SoilRecordResponse]:
    """List historical soil records strictly belonging to the authenticated farmer."""
    user_uuid = uuid.UUID(current_user.user_id)
    if farm_id is not None:
        UserOwnedRepository(Farm, db).get_owned_or_raise(farm_id, user_uuid)

    stmt = (
        select(SoilRecord)
        .options(joinedload(SoilRecord.farm))
        .where(SoilRecord.user_id == user_uuid)
    )
    if farm_id is not None:
        stmt = stmt.where(SoilRecord.farm_id == farm_id)
    stmt = stmt.order_by(SoilRecord.sample_date.desc(), SoilRecord.created_at.desc()).offset(offset).limit(limit)
    rows = list(db.scalars(stmt).all())
    return [_serialize_soil_record(row) for row in rows]


def create_soil_record_for_user(
    current_user: AuthenticatedUser,
    payload: SoilRecordCreateRequest,
    db: Session,
) -> SoilRecordResponse:
    """Persist a soil test record on a farm owned by the authenticated farmer."""
    user_uuid = uuid.UUID(current_user.user_id)
    farm = UserOwnedRepository(Farm, db).get_owned_or_raise(payload.farm_id, user_uuid)

    micro_dict: Optional[Dict[str, Any]] = None
    if payload.micronutrients is not None:
        cleaned = {
            k: float(v)
            for k, v in payload.micronutrients.model_dump().items()
            if v is not None
        }
        micro_dict = cleaned if cleaned else None

    record = SoilRecord(
        user_id=user_uuid,
        farm_id=farm.id,
        sample_date=payload.sample_date,
        soil_health_card_number=payload.soil_health_card_number,
        ph_level=payload.ph_level,
        ec_ds_m=payload.ec_ds_m,
        organic_carbon_pct=payload.organic_carbon_pct,
        nitrogen_kg_ha=payload.nitrogen_kg_ha,
        phosphorus_kg_ha=payload.phosphorus_kg_ha,
        potassium_kg_ha=payload.potassium_kg_ha,
        moisture_pct=payload.moisture_pct,
        micronutrients=micro_dict,
        lab_source=payload.lab_source,
        recommendations=payload.recommendations,
    )
    created = UserOwnedRepository(SoilRecord, db).create(record)
    created.farm = farm
    return _serialize_soil_record(created)


def delete_soil_record_for_user(
    record_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    """Delete a soil record after verifying farmer ownership."""
    UserOwnedRepository(SoilRecord, db).delete_for_user(
        record_id, uuid.UUID(current_user.user_id)
    )

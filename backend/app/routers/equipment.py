"""Equipment management API routes."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.errors import DuplicateKeyError

from app.core.deps import get_current_user, require_roles
from app.core.security import sanitize_text
from app.db.mongodb import get_database
from app.models.auth import UserPublic, UserRole
from app.models.equipment import EquipmentCreate, EquipmentRecord, EquipmentUpdate
from app.models.incident import IncidentStatus

router = APIRouter(prefix="/api/equipment", tags=["Equipment"])


async def _enrich_equipment(db, doc: dict, org_id: str) -> EquipmentRecord:
    """Attach live incident counts from MongoDB to an equipment record."""
    eq_id = doc["equipment_id"]
    total = await db.incidents.count_documents(
        {"organization_id": org_id, "equipment_id": eq_id}
    )
    active = await db.incidents.count_documents(
        {
            "organization_id": org_id,
            "equipment_id": eq_id,
            "status": {
                "$in": [
                    IncidentStatus.REPORTED.value,
                    IncidentStatus.UNDER_INVESTIGATION.value,
                    IncidentStatus.AWAITING_FEEDBACK.value,
                    IncidentStatus.REOPENED.value,
                ]
            },
        }
    )
    repeats = await db.incidents.count_documents(
        {
            "organization_id": org_id,
            "equipment_id": eq_id,
            "is_repeat_incident": True,
        }
    )
    return EquipmentRecord(
        equipment_id=eq_id,
        organization_id=doc["organization_id"],
        name=doc["name"],
        category=doc["category"],
        manufacturer=doc["manufacturer"],
        model=doc["model"],
        serial_number=doc["serial_number"],
        installation_date=doc["installation_date"],
        location=doc["location"],
        operating_environment=doc["operating_environment"],
        status=doc["status"],
        notes=doc.get("notes"),
        is_synthetic=doc.get("is_synthetic", False),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
        incident_count=total,
        active_incident_count=active,
        repeat_incident_count=repeats,
    )


@router.get("", response_model=list[EquipmentRecord])
async def list_equipment(
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    current_user: UserPublic = Depends(get_current_user),
) -> list[EquipmentRecord]:
    """List all equipment belonging to the authenticated user's organization."""
    db = get_database()
    query: dict = {"organization_id": current_user.organization_id}
    if category:
        query["category"] = category
    if status_filter:
        query["status"] = status_filter
    if search:
        safe_q = sanitize_text(search, max_length=100)
        query["$or"] = [
            {"equipment_id": {"$regex": safe_q, "$options": "i"}},
            {"name": {"$regex": safe_q, "$options": "i"}},
            {"location": {"$regex": safe_q, "$options": "i"}},
        ]

    cursor = db.equipment.find(query).sort("equipment_id", 1)
    docs = await cursor.to_list(length=200)
    return [await _enrich_equipment(db, d, current_user.organization_id) for d in docs]


@router.post("", response_model=EquipmentRecord, status_code=status.HTTP_201_CREATED)
async def create_equipment(
    payload: EquipmentCreate,
    current_user: UserPublic = Depends(
        require_roles(UserRole.ADMIN, UserRole.MANAGER, UserRole.TECHNICIAN)
    ),
) -> EquipmentRecord:
    """Register a new industrial equipment asset."""
    db = get_database()
    now = datetime.now(timezone.utc)
    eq_id = payload.equipment_id.strip().upper()
    doc = {
        "equipment_id": eq_id,
        "organization_id": current_user.organization_id,
        "name": sanitize_text(payload.name, 120),
        "category": sanitize_text(payload.category, 80),
        "manufacturer": sanitize_text(payload.manufacturer, 80),
        "model": sanitize_text(payload.model, 80),
        "serial_number": sanitize_text(payload.serial_number, 80),
        "installation_date": payload.installation_date,
        "location": sanitize_text(payload.location, 120),
        "operating_environment": sanitize_text(payload.operating_environment, 200),
        "status": payload.status.value,
        "notes": sanitize_text(payload.notes, 1000) if payload.notes else None,
        "is_synthetic": False,
        "created_at": now,
        "updated_at": now,
    }
    try:
        await db.equipment.insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Equipment '{eq_id}' already exists in this organization.",
        ) from exc

    return await _enrich_equipment(db, doc, current_user.organization_id)


@router.get("/{equipment_id}", response_model=EquipmentRecord)
async def get_equipment(
    equipment_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> EquipmentRecord:
    """Retrieve a single equipment record scoped to the user's organization."""
    db = get_database()
    doc = await db.equipment.find_one(
        {
            "organization_id": current_user.organization_id,
            "equipment_id": equipment_id.upper(),
        }
    )
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipment '{equipment_id}' not found.",
        )
    return await _enrich_equipment(db, doc, current_user.organization_id)


@router.patch("/{equipment_id}", response_model=EquipmentRecord)
async def update_equipment(
    equipment_id: str,
    payload: EquipmentUpdate,
    current_user: UserPublic = Depends(
        require_roles(UserRole.ADMIN, UserRole.MANAGER, UserRole.TECHNICIAN)
    ),
) -> EquipmentRecord:
    """Update equipment metadata or operational status."""
    db = get_database()
    updates: dict = {}
    if payload.name is not None:
        updates["name"] = sanitize_text(payload.name, 120)
    if payload.category is not None:
        updates["category"] = sanitize_text(payload.category, 80)
    if payload.manufacturer is not None:
        updates["manufacturer"] = sanitize_text(payload.manufacturer, 80)
    if payload.model is not None:
        updates["model"] = sanitize_text(payload.model, 80)
    if payload.location is not None:
        updates["location"] = sanitize_text(payload.location, 120)
    if payload.operating_environment is not None:
        updates["operating_environment"] = sanitize_text(
            payload.operating_environment, 200
        )
    if payload.status is not None:
        updates["status"] = payload.status.value
    if payload.notes is not None:
        updates["notes"] = sanitize_text(payload.notes, 1000)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid update fields provided.",
        )

    updates["updated_at"] = datetime.now(timezone.utc)
    result = await db.equipment.find_one_and_update(
        {
            "organization_id": current_user.organization_id,
            "equipment_id": equipment_id.upper(),
        },
        {"$set": updates},
        return_document=True,
    )
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipment '{equipment_id}' not found.",
        )
    return await _enrich_equipment(db, result, current_user.organization_id)


@router.delete("/{equipment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_equipment(
    equipment_id: str,
    current_user: UserPublic = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> None:
    """Delete an equipment record (Administrator or Maintenance Manager only)."""
    db = get_database()
    result = await db.equipment.delete_one(
        {
            "organization_id": current_user.organization_id,
            "equipment_id": equipment_id.upper(),
        }
    )
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipment '{equipment_id}' not found.",
        )

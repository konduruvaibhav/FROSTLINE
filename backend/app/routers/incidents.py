"""Incident management API routes including resolution and Hindsight retention."""

from datetime import datetime, timezone
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.deps import get_current_user
from app.core.security import sanitize_text
from app.db.mongodb import get_database
from app.models.auth import UserPublic
from app.models.equipment import EquipmentStatus
from app.models.incident import (
    IncidentCreate,
    IncidentRecord,
    IncidentResolveRequest,
    IncidentStatus,
    IncidentUpdate,
    VerificationStatus,
)
from app.services.hindsight_service import hindsight_service

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


def _to_record(doc: dict) -> IncidentRecord:
    """Convert MongoDB document to IncidentRecord."""
    return IncidentRecord(
        incident_id=doc["incident_id"],
        organization_id=doc["organization_id"],
        equipment_id=doc["equipment_id"],
        equipment_name=doc.get("equipment_name"),
        equipment_category=doc.get("equipment_category"),
        reported_symptoms=doc["reported_symptoms"],
        description=doc["description"],
        severity=doc["severity"],
        fault_category=doc.get("fault_category", "General"),
        status=doc["status"],
        reported_at=doc["reported_at"],
        technician_id=doc["technician_id"],
        technician_name=doc["technician_name"],
        environmental_conditions=doc["environmental_conditions"],
        equipment_operating_state=doc["equipment_operating_state"],
        investigation_notes=doc.get("investigation_notes"),
        intervention_performed=doc.get("intervention_performed"),
        resolution=doc.get("resolution"),
        outcome_succeeded=doc.get("outcome_succeeded"),
        verification_status=doc.get(
            "verification_status", VerificationStatus.UNVERIFIED.value
        ),
        recommendation_accepted=doc.get("recommendation_accepted"),
        technician_feedback=doc.get("technician_feedback"),
        hindsight_retained=doc.get("hindsight_retained", False),
        hindsight_document_id=doc.get("hindsight_document_id"),
        is_repeat_incident=doc.get("is_repeat_incident", False),
        is_synthetic=doc.get("is_synthetic", False),
        resolved_at=doc.get("resolved_at"),
        updated_at=doc["updated_at"],
    )


@router.get("", response_model=list[IncidentRecord])
async def list_incidents(
    equipment_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    severity: Optional[str] = Query(default=None),
    current_user: UserPublic = Depends(get_current_user),
) -> list[IncidentRecord]:
    """List incidents scoped to the user's organization."""
    db = get_database()
    query: dict = {"organization_id": current_user.organization_id}
    if equipment_id:
        query["equipment_id"] = equipment_id.upper()
    if status_filter:
        query["status"] = status_filter
    if severity:
        query["severity"] = severity

    docs = await db.incidents.find(query).sort("reported_at", -1).to_list(length=300)
    return [_to_record(d) for d in docs]


@router.post("", response_model=IncidentRecord, status_code=status.HTTP_201_CREATED)
async def create_incident(
    payload: IncidentCreate,
    current_user: UserPublic = Depends(get_current_user),
) -> IncidentRecord:
    """Report a new equipment incident and detect repeat-incident status."""
    db = get_database()
    eq_id = payload.equipment_id.strip().upper()
    equipment = await db.equipment.find_one(
        {"organization_id": current_user.organization_id, "equipment_id": eq_id}
    )
    if not equipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipment '{eq_id}' not found in your organization.",
        )

    prior_count = await db.incidents.count_documents(
        {"organization_id": current_user.organization_id, "equipment_id": eq_id}
    )

    now = datetime.now(timezone.utc)
    incident_id = f"INC-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    symptoms = [sanitize_text(s, 200) for s in payload.reported_symptoms if s.strip()]

    doc = {
        "incident_id": incident_id,
        "organization_id": current_user.organization_id,
        "equipment_id": eq_id,
        "equipment_name": equipment["name"],
        "equipment_category": equipment["category"],
        "reported_symptoms": symptoms,
        "description": sanitize_text(payload.description, 3000),
        "severity": payload.severity.value,
        "fault_category": sanitize_text(payload.fault_category, 80),
        "status": IncidentStatus.REPORTED.value,
        "reported_at": now,
        "technician_id": current_user.user_id,
        "technician_name": current_user.name,
        "environmental_conditions": sanitize_text(payload.environmental_conditions, 300),
        "equipment_operating_state": sanitize_text(
            payload.equipment_operating_state, 200
        ),
        "investigation_notes": (
            sanitize_text(payload.investigation_notes, 3000)
            if payload.investigation_notes
            else None
        ),
        "intervention_performed": None,
        "resolution": None,
        "outcome_succeeded": None,
        "verification_status": VerificationStatus.UNVERIFIED.value,
        "recommendation_accepted": None,
        "technician_feedback": None,
        "hindsight_retained": False,
        "hindsight_document_id": None,
        "is_repeat_incident": prior_count > 0,
        "is_synthetic": False,
        "resolved_at": None,
        "updated_at": now,
    }
    await db.incidents.insert_one(doc)

    # Mark equipment degraded/under maintenance if high/critical
    if payload.severity.value in ("High", "Critical"):
        await db.equipment.update_one(
            {"organization_id": current_user.organization_id, "equipment_id": eq_id},
            {
                "$set": {
                    "status": EquipmentStatus.DEGRADED.value,
                    "updated_at": now,
                }
            },
        )

    return _to_record(doc)


@router.get("/{incident_id}", response_model=IncidentRecord)
async def get_incident(
    incident_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> IncidentRecord:
    """Fetch a single incident by ID."""
    db = get_database()
    doc = await db.incidents.find_one(
        {
            "organization_id": current_user.organization_id,
            "incident_id": incident_id,
        }
    )
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )
    return _to_record(doc)


@router.patch("/{incident_id}", response_model=IncidentRecord)
async def update_incident(
    incident_id: str,
    payload: IncidentUpdate,
    current_user: UserPublic = Depends(get_current_user),
) -> IncidentRecord:
    """Update incident status or investigation notes."""
    db = get_database()
    updates: dict = {}
    if payload.status is not None:
        updates["status"] = payload.status.value
    if payload.severity is not None:
        updates["severity"] = payload.severity.value
    if payload.investigation_notes is not None:
        updates["investigation_notes"] = sanitize_text(payload.investigation_notes, 3000)
    if payload.environmental_conditions is not None:
        updates["environmental_conditions"] = sanitize_text(
            payload.environmental_conditions, 300
        )
    if payload.equipment_operating_state is not None:
        updates["equipment_operating_state"] = sanitize_text(
            payload.equipment_operating_state, 200
        )

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid update fields provided.",
        )

    updates["updated_at"] = datetime.now(timezone.utc)
    result = await db.incidents.find_one_and_update(
        {"organization_id": current_user.organization_id, "incident_id": incident_id},
        {"$set": updates},
        return_document=True,
    )
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )
    return _to_record(result)


@router.post("/{incident_id}/resolve", response_model=dict)
async def resolve_incident(
    incident_id: str,
    payload: IncidentResolveRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> dict:
    """Record technician intervention, outcome verification, learning loop, and Hindsight retain."""
    db = get_database()
    existing = await db.incidents.find_one(
        {"organization_id": current_user.organization_id, "incident_id": incident_id}
    )
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )

    now = datetime.now(timezone.utc)
    intervention = sanitize_text(payload.intervention_performed, 1500)
    resolution = sanitize_text(payload.resolution_summary, 2000)
    feedback = (
        sanitize_text(payload.technician_feedback, 1500)
        if payload.technician_feedback
        else None
    )

    new_status = (
        IncidentStatus.RESOLVED.value
        if payload.outcome_succeeded
        and payload.verification_status == VerificationStatus.VERIFIED_SUCCESS
        else IncidentStatus.AWAITING_FEEDBACK.value
    )
    if not payload.outcome_succeeded:
        new_status = IncidentStatus.REOPENED.value

    retain_result = None
    hindsight_retained = False
    hindsight_doc_id = None
    retain_error = None

    if payload.retain_to_hindsight:
        retain_result = await hindsight_service.retain_incident_memory(
            organization_id=current_user.organization_id,
            equipment_id=existing["equipment_id"],
            incident_id=incident_id,
            incident_summary=(
                f"Symptoms: {', '.join(existing['reported_symptoms'])}. "
                f"{existing['description']}"
            ),
            investigation=existing.get("investigation_notes") or "Technician inspection",
            intervention=intervention,
            outcome=resolution,
            outcome_succeeded=payload.outcome_succeeded,
            verification_status=payload.verification_status.value,
            environmental_conditions=existing.get("environmental_conditions"),
            timestamp=now,
            triggered_by=current_user.email,
        )
        hindsight_retained = retain_result.success
        hindsight_doc_id = retain_result.document_id
        retain_error = retain_result.error

    updated = await db.incidents.find_one_and_update(
        {"organization_id": current_user.organization_id, "incident_id": incident_id},
        {
            "$set": {
                "status": new_status,
                "intervention_performed": intervention,
                "resolution": resolution,
                "outcome_succeeded": payload.outcome_succeeded,
                "verification_status": payload.verification_status.value,
                "recommendation_accepted": payload.recommendation_accepted,
                "technician_feedback": feedback,
                "hindsight_retained": hindsight_retained,
                "hindsight_document_id": hindsight_doc_id,
                "resolved_at": now if new_status == IncidentStatus.RESOLVED.value else None,
                "updated_at": now,
            }
        },
        return_document=True,
    )

    if new_status == IncidentStatus.RESOLVED.value:
        await db.equipment.update_one(
            {
                "organization_id": current_user.organization_id,
                "equipment_id": existing["equipment_id"],
            },
            {
                "$set": {
                    "status": EquipmentStatus.OPERATIONAL.value,
                    "updated_at": now,
                }
            },
        )

    await db.learning_loops.insert_one(
        {
            "loop_id": f"LOOP-{uuid.uuid4().hex[:10].upper()}",
            "organization_id": current_user.organization_id,
            "incident_id": incident_id,
            "equipment_id": existing["equipment_id"],
            "recommendation_accepted": payload.recommendation_accepted,
            "action_performed": intervention,
            "outcome_succeeded": payload.outcome_succeeded,
            "verification_status": payload.verification_status.value,
            "hindsight_retained": hindsight_retained,
            "technician_id": current_user.user_id,
            "timestamp": now,
        }
    )

    return {
        "incident": _to_record(updated).model_dump(mode="json"),
        "hindsight_retain": (
            retain_result.model_dump(mode="json") if retain_result else None
        ),
        "retain_error": retain_error,
    }

"""Memory Explorer and Hindsight operation API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.deps import get_current_user
from app.db.mongodb import get_database
from app.models.auth import UserPublic
from app.models.memory import (
    MemoryAuditRecord,
    MemoryRecallRequest,
    MemoryRecallResponse,
    MemoryRetainRequest,
    MemoryRetainResponse,
)
from app.services.hindsight_service import hindsight_service

router = APIRouter(prefix="/api/memory", tags=["Memory"])


@router.post("/retain", response_model=MemoryRetainResponse)
async def retain_memory(
    payload: MemoryRetainRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> MemoryRetainResponse:
    """Explicitly retain a structured maintenance experience in Hindsight."""
    return await hindsight_service.retain_incident_memory(
        organization_id=current_user.organization_id,
        equipment_id=payload.equipment_id,
        incident_id=payload.incident_id,
        incident_summary=payload.incident_summary,
        investigation=payload.investigation,
        intervention=payload.intervention,
        outcome=payload.outcome,
        outcome_succeeded=payload.outcome_succeeded,
        verification_status=payload.verification_status,
        environmental_conditions=payload.environmental_conditions,
        timestamp=payload.timestamp,
        triggered_by=current_user.email,
    )


@router.post("/recall", response_model=MemoryRecallResponse)
async def recall_memory(
    payload: MemoryRecallRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> MemoryRecallResponse:
    """Execute a live Hindsight recall query scoped to the user's organization."""
    return await hindsight_service.recall_memories(
        organization_id=current_user.organization_id,
        query=payload.query,
        equipment_id=payload.equipment_id,
        limit=payload.limit,
        triggered_by=current_user.email,
    )


@router.get("/activity", response_model=list[MemoryAuditRecord])
async def get_memory_activity(
    operation: Optional[str] = Query(default=None),
    equipment_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: UserPublic = Depends(get_current_user),
) -> list[MemoryAuditRecord]:
    """Return recent Hindsight retain/recall audit logs for the Memory Explorer."""
    db = get_database()
    query: dict = {"organization_id": current_user.organization_id}
    if operation:
        query["operation"] = operation
    if equipment_id:
        query["equipment_id"] = equipment_id.upper()

    docs = (
        await db.memory_audit_logs.find(query)
        .sort("timestamp", -1)
        .limit(limit)
        .to_list(length=limit)
    )
    return [MemoryAuditRecord(**{k: v for k, v in d.items() if k != "_id"}) for d in docs]


@router.get("/equipment/{equipment_id}", response_model=MemoryRecallResponse)
async def get_equipment_memories(
    equipment_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> MemoryRecallResponse:
    """Recall Hindsight memories associated with a specific equipment asset."""
    eq_id = equipment_id.strip().upper()
    return await hindsight_service.recall_memories(
        organization_id=current_user.organization_id,
        query=f"Maintenance history, incidents, interventions, and outcomes for {eq_id}",
        equipment_id=eq_id,
        limit=12,
        triggered_by=current_user.email,
    )

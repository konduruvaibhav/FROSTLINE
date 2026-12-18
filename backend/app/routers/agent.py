"""AI Agent API routes: chat, incident analysis, and memory comparison."""

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.deps import get_current_user
from app.core.rate_limit import limiter
from app.core.security import sanitize_text
from app.db.mongodb import get_database
from app.models.agent import (
    AgentAnalyzeIncidentRequest,
    AgentChatRequest,
    AgentCompareMemoryRequest,
    AgentStructuredResponse,
    MemoryComparisonResult,
)
from app.models.auth import UserPublic
from app.services.groq_agent_service import groq_agent_service

router = APIRouter(prefix="/api/agent", tags=["AI Agent"])


@router.post("/chat", response_model=AgentStructuredResponse)
@limiter.limit("30/minute")
async def agent_chat(
    request: Request,
    payload: AgentChatRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> AgentStructuredResponse:
    """Ask the FROSTLINE AI Agent a natural-language maintenance question."""
    return await groq_agent_service.run_with_memory(
        organization_id=current_user.organization_id,
        user_id=current_user.user_id,
        user_email=current_user.email,
        message=sanitize_text(payload.message, 3000),
        equipment_id=payload.equipment_id,
        incident_id=payload.incident_id,
        session_id=payload.session_id,
    )


@router.post("/analyze-incident", response_model=AgentStructuredResponse)
@limiter.limit("20/minute")
async def analyze_incident(
    request: Request,
    payload: AgentAnalyzeIncidentRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> AgentStructuredResponse:
    """Investigate a specific incident using Hindsight recall and Groq reasoning."""
    db = get_database()
    inc = await db.incidents.find_one(
        {
            "organization_id": current_user.organization_id,
            "incident_id": payload.incident_id,
        }
    )
    if not inc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{payload.incident_id}' not found.",
        )

    prompt = (
        f"Investigate incident {inc['incident_id']} on equipment {inc['equipment_id']} "
        f"({inc.get('equipment_name', '')}).\n"
        f"Reported symptoms: {', '.join(inc['reported_symptoms'])}.\n"
        f"Description: {inc['description']}\n"
        f"Environment: {inc['environmental_conditions']}.\n"
        "Recall relevant historical experiences, compare failed vs successful interventions, "
        "and recommend diagnostic checks for technician verification."
    )
    return await groq_agent_service.run_with_memory(
        organization_id=current_user.organization_id,
        user_id=current_user.user_id,
        user_email=current_user.email,
        message=prompt,
        equipment_id=inc["equipment_id"],
        incident_id=inc["incident_id"],
    )


@router.post("/compare-memory", response_model=MemoryComparisonResult)
@limiter.limit("15/minute")
async def compare_memory(
    request: Request,
    payload: AgentCompareMemoryRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> MemoryComparisonResult:
    """Execute Scenario A (Without Memory) vs Scenario B (With Hindsight Memory) live."""
    eq_id = payload.equipment_id.strip().upper()
    symptoms = [sanitize_text(s, 200) for s in payload.symptoms if s.strip()]
    desc = sanitize_text(payload.description, 2000)

    without_mem = await groq_agent_service.run_without_memory(
        organization_id=current_user.organization_id,
        equipment_id=eq_id,
        symptoms=symptoms,
        description=desc,
    )

    with_mem_prompt = (
        f"New incident on {eq_id}.\n"
        f"Symptoms: {', '.join(symptoms)}.\n"
        f"Description: {desc}\n"
        "Retrieve relevant historical experiences from Hindsight, identify any failed and "
        "successful previous interventions, and provide an evidence-supported recommendation."
    )
    with_mem = await groq_agent_service.run_with_memory(
        organization_id=current_user.organization_id,
        user_id=current_user.user_id,
        user_email=current_user.email,
        message=with_mem_prompt,
        equipment_id=eq_id,
        incident_id=payload.incident_id,
    )

    differences: list[str] = []
    if with_mem.recalled_memories:
        differences.append(
            f"Retrieved {len(with_mem.recalled_memories)} historical Hindsight memories vs 0 without memory."
        )
    if with_mem.failed_interventions_noted:
        differences.append(
            f"Identified {len(with_mem.failed_interventions_noted)} previously unsuccessful intervention(s) to avoid repeating."
        )
    if with_mem.successful_interventions_noted:
        differences.append(
            f"Surfaced {len(with_mem.successful_interventions_noted)} verified successful intervention(s) for technician verification."
        )
    if not differences:
        differences.append(
            "Hindsight recall ran; no prior matching memories were available for this scenario."
        )

    return MemoryComparisonResult(
        equipment_id=eq_id,
        symptoms=symptoms,
        description=desc,
        without_memory=without_mem,
        with_memory=with_mem,
        key_differences=differences,
    )


@router.get("/sessions")
async def list_agent_sessions(
    current_user: UserPublic = Depends(get_current_user),
) -> list[dict]:
    """List recent AI Agent conversation sessions for the authenticated user."""
    db = get_database()
    docs = (
        await db.agent_sessions.find(
            {
                "organization_id": current_user.organization_id,
                "user_id": current_user.user_id,
            }
        )
        .sort("updated_at", -1)
        .limit(20)
        .to_list(length=20)
    )
    return [
        {
            "session_id": d["session_id"],
            "equipment_id": d.get("equipment_id"),
            "incident_id": d.get("incident_id"),
            "turn_count": len(d.get("turns", [])),
            "turns": d.get("turns", []),
            "updated_at": d["updated_at"].isoformat(),
        }
        for d in docs
    ]

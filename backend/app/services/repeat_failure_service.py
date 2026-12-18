"""Signature Feature: Repeat-Failure Intelligence Engine."""

from typing import Optional

from fastapi import HTTPException, status

from app.db.mongodb import get_database
from app.models.analytics import RepeatFailureAnalysis, RepeatFailureIntervention
from app.models.incident import VerificationStatus
from app.services.hindsight_service import hindsight_service


def _symptom_overlap_score(current: list[str], historical: list[str]) -> int:
    """Compute token overlap between current and historical symptoms."""
    cur_tokens = {
        tok.lower().strip(".,;:")
        for s in current
        for tok in s.split()
        if len(tok) > 2
    }
    hist_tokens = {
        tok.lower().strip(".,;:")
        for s in historical
        for tok in s.split()
        if len(tok) > 2
    }
    return len(cur_tokens & hist_tokens)


async def analyze_repeat_failures(
    organization_id: str,
    equipment_id: str,
    current_symptoms: Optional[list[str]] = None,
    triggered_by: str = "system",
) -> RepeatFailureAnalysis:
    """Compare current symptoms against same-equipment, cross-equipment, and Hindsight history."""
    db = get_database()
    eq_id = equipment_id.strip().upper()

    equipment = await db.equipment.find_one(
        {"organization_id": organization_id, "equipment_id": eq_id}
    )
    if not equipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipment '{eq_id}' not found.",
        )

    symptoms = [s.strip() for s in (current_symptoms or []) if s.strip()]
    if not symptoms:
        latest = await db.incidents.find_one(
            {"organization_id": organization_id, "equipment_id": eq_id},
            sort=[("reported_at", -1)],
        )
        symptoms = (
            latest["reported_symptoms"]
            if latest
            else [f"{equipment['category']} performance anomaly"]
        )

    # Fetch historical incidents with recorded interventions in this organization
    same_docs = (
        await db.incidents.find(
            {
                "organization_id": organization_id,
                "equipment_id": eq_id,
                "intervention_performed": {"$ne": None},
            }
        )
        .sort("reported_at", -1)
        .to_list(length=50)
    )

    cross_docs = (
        await db.incidents.find(
            {
                "organization_id": organization_id,
                "equipment_id": {"$ne": eq_id},
                "equipment_category": equipment["category"],
                "intervention_performed": {"$ne": None},
            }
        )
        .sort("reported_at", -1)
        .to_list(length=50)
    )

    same_matches: list[RepeatFailureIntervention] = []
    cross_matches: list[RepeatFailureIntervention] = []
    failed: list[RepeatFailureIntervention] = []
    successful: list[RepeatFailureIntervention] = []
    unverified: list[RepeatFailureIntervention] = []

    def _classify(doc: dict, is_same: bool) -> RepeatFailureIntervention:
        item = RepeatFailureIntervention(
            incident_id=doc["incident_id"],
            equipment_id=doc["equipment_id"],
            same_equipment=is_same,
            symptoms=doc["reported_symptoms"],
            intervention=doc["intervention_performed"],
            outcome_succeeded=doc.get("outcome_succeeded"),
            verification_status=doc.get(
                "verification_status", VerificationStatus.UNVERIFIED.value
            ),
            reported_at=doc["reported_at"],
        )
        if item.outcome_succeeded is False:
            failed.append(item)
        elif (
            item.outcome_succeeded is True
            and item.verification_status == VerificationStatus.VERIFIED_SUCCESS.value
        ):
            successful.append(item)
        else:
            unverified.append(item)
        return item

    for d in same_docs:
        same_matches.append(_classify(d, True))

    for d in cross_docs:
        if _symptom_overlap_score(symptoms, d["reported_symptoms"]) > 0:
            cross_matches.append(_classify(d, False))

    # Execute genuine Hindsight recall
    recall_query = (
        f"Equipment {eq_id} ({equipment['category']}) symptoms: {', '.join(symptoms)}. "
        "Previous failed and successful repair interventions."
    )
    recall_resp = await hindsight_service.recall_memories(
        organization_id=organization_id,
        query=recall_query,
        equipment_id=eq_id,
        limit=10,
        triggered_by=f"repeat-failure:{triggered_by}",
    )

    synthesis_parts = [
        f"Analyzed {len(same_matches)} historical intervention(s) on {eq_id} "
        f"and {len(cross_matches)} symptom-matching intervention(s) on peer {equipment['category']} units."
    ]
    if failed:
        synthesis_parts.append(
            f"Identified {len(failed)} previously unsuccessful intervention(s) "
            f"(e.g., '{failed[0].intervention}' on {failed[0].equipment_id}) where symptoms recurred."
        )
    if successful:
        synthesis_parts.append(
            f"Identified {len(successful)} verified successful intervention(s) "
            f"(e.g., '{successful[0].intervention}' on {successful[0].equipment_id})."
        )
    if recall_resp.success:
        synthesis_parts.append(
            f"Hindsight recall returned {len(recall_resp.results)} contextual memory item(s)."
        )
    else:
        synthesis_parts.append(
            f"Hindsight recall unavailable ({recall_resp.error}); showing structured incident records only."
        )

    steps: list[str] = []
    if successful:
        steps.append(
            f"Inspect and verify whether conditions match prior verified fix: '{successful[0].intervention}' ({successful[0].incident_id})."
        )
    if failed:
        steps.append(
            f"Avoid repeating '{failed[0].intervention}' without new diagnostic evidence, as it failed on {failed[0].equipment_id} ({failed[0].incident_id})."
        )
    steps.append(
        "Follow lockout/tagout and OEM safety procedures before performing any invasive inspection."
    )
    steps.append(
        "Record technician feedback and verification outcome after intervention so Hindsight retains the result."
    )

    return RepeatFailureAnalysis(
        equipment_id=eq_id,
        equipment_name=equipment["name"],
        current_symptoms=symptoms,
        same_equipment_matches=same_matches,
        cross_equipment_matches=cross_matches,
        failed_interventions=failed,
        successful_interventions=successful,
        unverified_interventions=unverified,
        hindsight_memories=recall_resp.results if recall_resp.success else [],
        hindsight_error=recall_resp.error if not recall_resp.success else None,
        synthesis=" ".join(synthesis_parts),
        recommended_verification_steps=steps,
    )

"""Analytics API routes computing live statistics from MongoDB."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from typing import Optional

from app.core.deps import get_current_user
from app.db.mongodb import get_database
from app.models.analytics import DashboardOverview, RepeatFailureAnalysis
from app.models.auth import UserPublic
from app.models.equipment import EquipmentStatus
from app.models.incident import IncidentStatus, VerificationStatus
from app.services.repeat_failure_service import analyze_repeat_failures

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview", response_model=DashboardOverview)
async def get_dashboard_overview(
    current_user: UserPublic = Depends(get_current_user),
) -> DashboardOverview:
    """Compute real-time dashboard metrics from MongoDB for the user's organization."""
    db = get_database()
    org_id = current_user.organization_id

    total_equipment = await db.equipment.count_documents({"organization_id": org_id})
    operational_equipment = await db.equipment.count_documents(
        {"organization_id": org_id, "status": EquipmentStatus.OPERATIONAL.value}
    )
    active_incidents = await db.incidents.count_documents(
        {
            "organization_id": org_id,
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
    resolved_incidents = await db.incidents.count_documents(
        {"organization_id": org_id, "status": IncidentStatus.RESOLVED.value}
    )
    repeated_incidents = await db.incidents.count_documents(
        {"organization_id": org_id, "is_repeat_incident": True}
    )
    pending_technician_actions = await db.incidents.count_documents(
        {
            "organization_id": org_id,
            "status": {
                "$in": [
                    IncidentStatus.AWAITING_FEEDBACK.value,
                    IncidentStatus.REPORTED.value,
                ]
            },
        }
    )
    verified_resolutions = await db.incidents.count_documents(
        {
            "organization_id": org_id,
            "verification_status": VerificationStatus.VERIFIED_SUCCESS.value,
        }
    )
    hindsight_ops = await db.memory_audit_logs.count_documents(
        {"organization_id": org_id, "success": True}
    )
    synthetic_eq = await db.equipment.count_documents(
        {"organization_id": org_id, "is_synthetic": True}
    )
    synthetic_inc = await db.incidents.count_documents(
        {"organization_id": org_id, "is_synthetic": True}
    )

    recent_docs = (
        await db.incidents.find({"organization_id": org_id})
        .sort("reported_at", -1)
        .limit(8)
        .to_list(length=8)
    )
    recent_incidents = [
        {
            "incident_id": d["incident_id"],
            "equipment_id": d["equipment_id"],
            "equipment_name": d.get("equipment_name", d["equipment_id"]),
            "severity": d["severity"],
            "status": d["status"],
            "reported_at": d["reported_at"].isoformat(),
            "technician_name": d["technician_name"],
            "is_repeat_incident": d.get("is_repeat_incident", False),
            "is_synthetic": d.get("is_synthetic", False),
        }
        for d in recent_docs
    ]

    cat_pipeline = [
        {"$match": {"organization_id": org_id}},
        {
            "$group": {
                "_id": "$fault_category",
                "count": {"$sum": 1},
                "resolved": {
                    "$sum": {
                        "$cond": [{"$eq": ["$status", IncidentStatus.RESOLVED.value]}, 1, 0]
                    }
                },
            }
        },
        {"$sort": {"count": -1}},
        {"$limit": 8},
    ]
    cat_docs = await db.incidents.aggregate(cat_pipeline).to_list(length=10)
    fault_categories = [
        {
            "category": d["_id"] or "General",
            "count": d["count"],
            "resolved": d["resolved"],
        }
        for d in cat_docs
    ]

    trend_pipeline = [
        {"$match": {"organization_id": org_id}},
        {
            "$group": {
                "_id": {
                    "$dateToString": {"format": "%Y-%m", "date": "$reported_at"}
                },
                "incidents": {"$sum": 1},
                "resolved": {
                    "$sum": {
                        "$cond": [{"$eq": ["$status", IncidentStatus.RESOLVED.value]}, 1, 0]
                    }
                },
                "repeats": {
                    "$sum": {"$cond": ["$is_repeat_incident", 1, 0]}
                },
            }
        },
        {"$sort": {"_id": 1}},
        {"$limit": 12},
    ]
    trend_docs = await db.incidents.aggregate(trend_pipeline).to_list(length=12)
    activity_trends = [
        {
            "period": d["_id"],
            "incidents": d["incidents"],
            "resolved": d["resolved"],
            "repeats": d["repeats"],
        }
        for d in trend_docs
    ]

    eq_docs = (
        await db.equipment.find({"organization_id": org_id})
        .sort("equipment_id", 1)
        .to_list(length=50)
    )
    equipment_reliability = []
    for eq in eq_docs:
        eq_id = eq["equipment_id"]
        inc_total = await db.incidents.count_documents(
            {"organization_id": org_id, "equipment_id": eq_id}
        )
        inc_resolved = await db.incidents.count_documents(
            {
                "organization_id": org_id,
                "equipment_id": eq_id,
                "status": IncidentStatus.RESOLVED.value,
            }
        )
        equipment_reliability.append(
            {
                "equipment_id": eq_id,
                "name": eq["name"],
                "category": eq["category"],
                "status": eq["status"],
                "total_incidents": inc_total,
                "resolved_incidents": inc_resolved,
            }
        )

    return DashboardOverview(
        total_equipment=total_equipment,
        operational_equipment=operational_equipment,
        active_incidents=active_incidents,
        resolved_incidents=resolved_incidents,
        repeated_incidents=repeated_incidents,
        pending_technician_actions=pending_technician_actions,
        verified_resolutions=verified_resolutions,
        hindsight_operations_count=hindsight_ops,
        synthetic_records_count=synthetic_eq + synthetic_inc,
        recent_incidents=recent_incidents,
        fault_categories=fault_categories,
        activity_trends=activity_trends,
        equipment_reliability=equipment_reliability,
    )


@router.get("/incidents")
async def get_incident_analytics(
    current_user: UserPublic = Depends(get_current_user),
) -> dict:
    """Return intervention outcomes and learning-loop acceptance metrics."""
    db = get_database()
    org_id = current_user.organization_id

    succeeded = await db.incidents.count_documents(
        {"organization_id": org_id, "outcome_succeeded": True}
    )
    failed = await db.incidents.count_documents(
        {"organization_id": org_id, "outcome_succeeded": False}
    )
    unverified = await db.incidents.count_documents(
        {"organization_id": org_id, "outcome_succeeded": None}
    )

    accepted = await db.learning_loops.count_documents(
        {"organization_id": org_id, "recommendation_accepted": True}
    )
    rejected = await db.learning_loops.count_documents(
        {"organization_id": org_id, "recommendation_accepted": False}
    )

    tech_pipeline = [
        {"$match": {"organization_id": org_id}},
        {
            "$group": {
                "_id": "$technician_name",
                "incidents_handled": {"$sum": 1},
                "verified_fixes": {
                    "$sum": {
                        "$cond": [{"$eq": ["$outcome_succeeded", True]}, 1, 0]
                    }
                },
            }
        },
        {"$sort": {"incidents_handled": -1}},
    ]
    tech_docs = await db.incidents.aggregate(tech_pipeline).to_list(length=20)

    return {
        "interventions": {
            "succeeded": succeeded,
            "failed": failed,
            "unverified": unverified,
        },
        "learning_loop": {
            "recommendations_accepted": accepted,
            "recommendations_rejected": rejected,
            "total_feedback_events": accepted + rejected,
        },
        "technician_activity": [
            {
                "technician": d["_id"],
                "incidents_handled": d["incidents_handled"],
                "verified_fixes": d["verified_fixes"],
            }
            for d in tech_docs
        ],
    }


class RepeatFailureAnalyzeRequest(BaseModel):
    """Request payload for Repeat-Failure Intelligence analysis."""

    equipment_id: str = Field(..., min_length=2, max_length=32)
    symptoms: list[str] = Field(default_factory=list)


@router.get("/repeat-failures", response_model=RepeatFailureAnalysis)
async def get_repeat_failures(
    equipment_id: str = Query(default="CR-104"),
    symptoms: Optional[str] = Query(default=None),
    current_user: UserPublic = Depends(get_current_user),
) -> RepeatFailureAnalysis:
    """Analyze repeat-failure patterns for an equipment asset."""
    symptom_list = [s.strip() for s in symptoms.split(",")] if symptoms else []
    return await analyze_repeat_failures(
        organization_id=current_user.organization_id,
        equipment_id=equipment_id,
        current_symptoms=symptom_list,
        triggered_by=current_user.email,
    )


@router.post("/repeat-failures/analyze", response_model=RepeatFailureAnalysis)
async def post_repeat_failures_analyze(
    payload: RepeatFailureAnalyzeRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> RepeatFailureAnalysis:
    """Run Repeat-Failure Intelligence analysis for specific symptoms."""
    return await analyze_repeat_failures(
        organization_id=current_user.organization_id,
        equipment_id=payload.equipment_id,
        current_symptoms=payload.symptoms,
        triggered_by=current_user.email,
    )

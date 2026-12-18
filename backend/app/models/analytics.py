"""Analytics and Repeat-Failure Intelligence Pydantic schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.memory import RecalledMemoryItem


class DashboardOverview(BaseModel):
    """Real-time operations dashboard metrics computed from MongoDB."""

    total_equipment: int
    operational_equipment: int
    active_incidents: int
    resolved_incidents: int
    repeated_incidents: int
    pending_technician_actions: int
    verified_resolutions: int
    hindsight_operations_count: int
    synthetic_records_count: int
    recent_incidents: list[dict]
    fault_categories: list[dict]
    activity_trends: list[dict]
    equipment_reliability: list[dict]


class RepeatFailureIntervention(BaseModel):
    """Historical intervention comparison item."""

    incident_id: str
    equipment_id: str
    same_equipment: bool
    symptoms: list[str]
    intervention: str
    outcome_succeeded: Optional[bool] = None
    verification_status: str
    reported_at: datetime


class RepeatFailureAnalysis(BaseModel):
    """Repeat-Failure Intelligence Engine output for an incident or equipment."""

    equipment_id: str
    equipment_name: str
    current_symptoms: list[str]
    same_equipment_matches: list[RepeatFailureIntervention] = Field(default_factory=list)
    cross_equipment_matches: list[RepeatFailureIntervention] = Field(default_factory=list)
    failed_interventions: list[RepeatFailureIntervention] = Field(default_factory=list)
    successful_interventions: list[RepeatFailureIntervention] = Field(default_factory=list)
    unverified_interventions: list[RepeatFailureIntervention] = Field(default_factory=list)
    hindsight_memories: list[RecalledMemoryItem] = Field(default_factory=list)
    hindsight_error: Optional[str] = None
    synthesis: str
    recommended_verification_steps: list[str] = Field(default_factory=list)

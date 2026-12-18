"""Incident management Pydantic schemas."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class IncidentSeverity(str, Enum):
    """Incident severity levels."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class IncidentStatus(str, Enum):
    """Incident lifecycle statuses."""

    REPORTED = "Reported"
    UNDER_INVESTIGATION = "Under Investigation"
    AWAITING_FEEDBACK = "Awaiting Technician Feedback"
    RESOLVED = "Resolved"
    REOPENED = "Reopened"


class VerificationStatus(str, Enum):
    """Verification state of a repair intervention."""

    UNVERIFIED = "Unverified"
    PENDING_FOLLOWUP = "Pending Follow-up"
    VERIFIED_SUCCESS = "Verified Success"
    VERIFIED_FAILED = "Verified Failed"


class IncidentCreate(BaseModel):
    """Payload to report a new equipment incident."""

    equipment_id: str = Field(..., min_length=2, max_length=32)
    reported_symptoms: list[str] = Field(..., min_length=1, max_length=15)
    description: str = Field(..., min_length=5, max_length=3000)
    severity: IncidentSeverity = IncidentSeverity.MEDIUM
    fault_category: str = Field(default="General", min_length=2, max_length=80)
    environmental_conditions: str = Field(default="Standard indoor", max_length=300)
    equipment_operating_state: str = Field(default="Running with fault", max_length=200)
    investigation_notes: Optional[str] = Field(default=None, max_length=3000)


class IncidentUpdate(BaseModel):
    """Payload to update an incident's investigation state."""

    status: Optional[IncidentStatus] = None
    severity: Optional[IncidentSeverity] = None
    investigation_notes: Optional[str] = Field(default=None, max_length=3000)
    environmental_conditions: Optional[str] = Field(default=None, max_length=300)
    equipment_operating_state: Optional[str] = Field(default=None, max_length=200)


class IncidentResolveRequest(BaseModel):
    """Payload to record technician feedback, intervention, and outcome verification."""

    intervention_performed: str = Field(..., min_length=3, max_length=1500)
    resolution_summary: str = Field(..., min_length=5, max_length=2000)
    outcome_succeeded: bool
    verification_status: VerificationStatus = VerificationStatus.VERIFIED_SUCCESS
    recommendation_accepted: Optional[bool] = None
    technician_feedback: Optional[str] = Field(default=None, max_length=1500)
    retain_to_hindsight: bool = True


class IncidentRecord(BaseModel):
    """Full incident document representation."""

    incident_id: str
    organization_id: str
    equipment_id: str
    equipment_name: Optional[str] = None
    equipment_category: Optional[str] = None
    reported_symptoms: list[str]
    description: str
    severity: IncidentSeverity
    fault_category: str
    status: IncidentStatus
    reported_at: datetime
    technician_id: str
    technician_name: str
    environmental_conditions: str
    equipment_operating_state: str
    investigation_notes: Optional[str] = None
    intervention_performed: Optional[str] = None
    resolution: Optional[str] = None
    outcome_succeeded: Optional[bool] = None
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    recommendation_accepted: Optional[bool] = None
    technician_feedback: Optional[str] = None
    hindsight_retained: bool = False
    hindsight_document_id: Optional[str] = None
    is_repeat_incident: bool = False
    is_synthetic: bool = False
    resolved_at: Optional[datetime] = None
    updated_at: datetime

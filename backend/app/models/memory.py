"""Hindsight memory integration Pydantic schemas."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class MemoryRetainRequest(BaseModel):
    """Payload to retain a structured operational memory in Hindsight."""

    equipment_id: str = Field(..., min_length=2, max_length=32)
    incident_id: Optional[str] = Field(default=None, max_length=64)
    incident_summary: str = Field(..., min_length=5, max_length=1500)
    investigation: str = Field(default="", max_length=1500)
    intervention: str = Field(..., min_length=3, max_length=1500)
    outcome: str = Field(..., min_length=3, max_length=1000)
    outcome_succeeded: Optional[bool] = None
    verification_status: str = Field(default="Unverified", max_length=64)
    environmental_conditions: Optional[str] = Field(default=None, max_length=300)
    timestamp: Optional[datetime] = None


class MemoryRecallRequest(BaseModel):
    """Payload to recall relevant memories from Hindsight."""

    query: str = Field(..., min_length=2, max_length=1000)
    equipment_id: Optional[str] = Field(default=None, max_length=32)
    limit: int = Field(default=10, ge=1, le=25)


class RecalledMemoryItem(BaseModel):
    """Single memory item returned by Hindsight recall."""

    memory_id: Optional[str] = None
    text: str
    memory_type: Optional[str] = None
    context: Optional[str] = None
    occurred_start: Optional[str] = None
    occurred_end: Optional[str] = None
    mentioned_at: Optional[str] = None
    document_id: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryRecallResponse(BaseModel):
    """Response from Hindsight recall including audit metadata."""

    success: bool
    bank_id: str
    query: str
    results: list[RecalledMemoryItem] = Field(default_factory=list)
    error: Optional[str] = None
    latency_ms: int = 0


class MemoryRetainResponse(BaseModel):
    """Response from Hindsight retain."""

    success: bool
    bank_id: str
    document_id: Optional[str] = None
    operation_id: Optional[str] = None
    error: Optional[str] = None
    latency_ms: int = 0


class MemoryAuditRecord(BaseModel):
    """Audit log entry for a Hindsight retain or recall operation."""

    audit_id: str
    organization_id: str
    bank_id: str
    operation: str  # "retain" | "recall" | "reflect"
    equipment_id: Optional[str] = None
    incident_id: Optional[str] = None
    query_or_summary: str
    success: bool
    result_count: int = 0
    results_preview: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    latency_ms: int = 0
    triggered_by: str
    timestamp: datetime

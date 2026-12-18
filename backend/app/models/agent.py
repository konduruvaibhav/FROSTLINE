"""AI Agent and Comparison Pydantic schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.memory import RecalledMemoryItem


class AgentChatRequest(BaseModel):
    """Natural-language query to the FROSTLINE AI Agent."""

    message: str = Field(..., min_length=2, max_length=3000)
    equipment_id: Optional[str] = Field(default=None, max_length=32)
    incident_id: Optional[str] = Field(default=None, max_length=64)
    session_id: Optional[str] = Field(default=None, max_length=64)


class AgentAnalyzeIncidentRequest(BaseModel):
    """Analyze a specific incident with Hindsight recall and Groq reasoning."""

    incident_id: str = Field(..., min_length=2, max_length=64)


class AgentCompareMemoryRequest(BaseModel):
    """Run live Before-Memory vs After-Memory comparison for an incident or query."""

    equipment_id: str = Field(..., min_length=2, max_length=32)
    symptoms: list[str] = Field(..., min_length=1, max_length=15)
    description: str = Field(..., min_length=5, max_length=2000)
    incident_id: Optional[str] = Field(default=None, max_length=64)


class AgentStructuredResponse(BaseModel):
    """Evidence-grounded response from FROSTLINE AI Agent."""

    session_id: str
    equipment_id: Optional[str] = None
    incident_id: Optional[str] = None
    answer: str
    historical_facts: list[str] = Field(default_factory=list)
    hypotheses: list[str] = Field(default_factory=list)
    recommended_checks: list[str] = Field(default_factory=list)
    failed_interventions_noted: list[str] = Field(default_factory=list)
    successful_interventions_noted: list[str] = Field(default_factory=list)
    referenced_incidents: list[str] = Field(default_factory=list)
    recalled_memories: list[RecalledMemoryItem] = Field(default_factory=list)
    hindsight_used: bool = False
    hindsight_error: Optional[str] = None
    tool_calls_executed: list[str] = Field(default_factory=list)
    model_used: str
    generated_at: datetime


class MemoryComparisonResult(BaseModel):
    """Side-by-side comparison of Without-Memory vs With-Hindsight-Memory execution."""

    equipment_id: str
    symptoms: list[str]
    description: str
    without_memory: AgentStructuredResponse
    with_memory: AgentStructuredResponse
    key_differences: list[str] = Field(default_factory=list)

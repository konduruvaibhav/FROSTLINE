"""Equipment Pydantic schemas."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class EquipmentStatus(str, Enum):
    """Operational status of industrial equipment."""

    OPERATIONAL = "Operational"
    DEGRADED = "Degraded"
    UNDER_MAINTENANCE = "Under Maintenance"
    OFFLINE = "Offline"


class EquipmentCreate(BaseModel):
    """Payload to register a new equipment asset."""

    equipment_id: str = Field(..., min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=80)
    manufacturer: str = Field(..., min_length=2, max_length=80)
    model: str = Field(..., min_length=1, max_length=80)
    serial_number: str = Field(..., min_length=2, max_length=80)
    installation_date: datetime
    location: str = Field(..., min_length=2, max_length=120)
    operating_environment: str = Field(..., min_length=2, max_length=200)
    status: EquipmentStatus = EquipmentStatus.OPERATIONAL
    notes: Optional[str] = Field(default=None, max_length=1000)


class EquipmentUpdate(BaseModel):
    """Payload to update an existing equipment asset."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    category: Optional[str] = Field(default=None, min_length=2, max_length=80)
    manufacturer: Optional[str] = Field(default=None, min_length=2, max_length=80)
    model: Optional[str] = Field(default=None, min_length=1, max_length=80)
    location: Optional[str] = Field(default=None, min_length=2, max_length=120)
    operating_environment: Optional[str] = Field(default=None, min_length=2, max_length=200)
    status: Optional[EquipmentStatus] = None
    notes: Optional[str] = Field(default=None, max_length=1000)


class EquipmentRecord(BaseModel):
    """Stored equipment document representation."""

    equipment_id: str
    organization_id: str
    name: str
    category: str
    manufacturer: str
    model: str
    serial_number: str
    installation_date: datetime
    location: str
    operating_environment: str
    status: EquipmentStatus
    notes: Optional[str] = None
    is_synthetic: bool = False
    created_at: datetime
    updated_at: datetime
    incident_count: int = 0
    active_incident_count: int = 0
    repeat_incident_count: int = 0

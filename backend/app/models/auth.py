"""Authentication and authorization Pydantic schemas."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserRole(str, Enum):
    """Supported RBAC roles in FROSTLINE."""

    ADMIN = "Administrator"
    MANAGER = "Maintenance Manager"
    TECHNICIAN = "Field Technician"


class UserRegisterRequest(BaseModel):
    """Payload for registering a new user account."""

    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = UserRole.TECHNICIAN
    organization_id: str = Field(default="org-frostline-demo", min_length=3, max_length=64)
    organization_name: Optional[str] = Field(default=None, max_length=120)


class UserLoginRequest(BaseModel):
    """Payload for authenticating an existing user."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    """Public user representation (never includes password hash)."""

    user_id: str
    name: str
    email: EmailStr
    role: UserRole
    organization_id: str
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT authentication response."""

    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserPublic

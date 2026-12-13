import uuid
import datetime
from typing import Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class StaffRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150, description="Legal full name")
    email: EmailStr = Field(..., description="Corporate staff email")
    username: str = Field(..., min_length=3, max_length=50, description="Unique login handle")
    password: str = Field(..., min_length=8, max_length=64, description="Raw password (min 8 chars)")
    role: Literal["ADMIN", "MANAGER", "TELLER", "AUDITOR"] = Field(
        ..., description="Role-Based Access Control authority"
    )


class LoginRequest(BaseModel):
    username: str = Field(..., description="Staff username")
    password: str = Field(..., description="Staff password")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str
    employee_id: uuid.UUID


class StaffResponse(BaseModel):
    employee_id: uuid.UUID
    full_name: str
    email: str
    username: str
    role: str
    is_active: bool
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

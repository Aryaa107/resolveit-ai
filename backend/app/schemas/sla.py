from datetime import datetime, timedelta, timezone
from typing import Optional
from pydantic import BaseModel, Field


class SLAPolicyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    priority: str = Field(pattern="^(Low|Medium|High|Critical)$")
    response_time_minutes: int = Field(ge=1)
    resolution_time_minutes: int = Field(ge=1)
    business_hours_only: bool = True
    business_hours_start: int = Field(default=9, ge=0, le=23)
    business_hours_end: int = Field(default=17, ge=0, le=23)
    business_days: str = Field(default="1,2,3,4,5")  # Mon-Fri
    is_active: bool = True


class SLAPolicyUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    response_time_minutes: Optional[int] = Field(default=None, ge=1)
    resolution_time_minutes: Optional[int] = Field(default=None, ge=1)
    business_hours_only: Optional[bool] = None
    business_hours_start: Optional[int] = Field(default=None, ge=0, le=23)
    business_hours_end: Optional[int] = Field(default=None, ge=0, le=23)
    business_days: Optional[str] = None
    is_active: Optional[bool] = None


class SLAPolicyResponse(BaseModel):
    id: int
    name: str
    priority: str
    response_time_minutes: int
    resolution_time_minutes: int
    business_hours_only: bool
    business_hours_start: int
    business_hours_end: int
    business_days: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SLATrackerResponse(BaseModel):
    id: int
    ticket_id: int
    policy_id: Optional[int] = None
    response_due_at: Optional[datetime] = None
    resolution_due_at: Optional[datetime] = None
    first_response_at: Optional[datetime] = None
    is_response_breached: bool
    is_resolution_breached: bool
    response_breached_at: Optional[datetime] = None
    resolution_breached_at: Optional[datetime] = None
    escalation_level: int
    last_escalated_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SLAComplianceResponse(BaseModel):
    total_tickets: int
    sla_met: int
    sla_breached: int
    compliance_percentage: float
    avg_response_time_minutes: float
    avg_resolution_time_minutes: float
    by_priority: dict
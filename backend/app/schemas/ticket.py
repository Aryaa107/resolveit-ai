
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TicketCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=5)
    category: str = Field(min_length=2, max_length=50)
    priority: str = Field(
        pattern="^(Low|Medium|High|Critical)$"
    )


class TicketResponse(BaseModel):
    id: int
    ticket_number: Optional[str] = None
    title: str
    category: str
    priority: str
    status: str
    description: Optional[str] = None
    created_by: Optional[int] = None
    creator_name: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    assigned_to_id: Optional[int] = None
    assigned_to_name: Optional[str] = None
    assigned_at: Optional[datetime] = None


class TicketHistoryResponse(BaseModel):
    id: int
    event_type: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    note: Optional[str] = None
    created_at: Optional[datetime] = None
    user_name: Optional[str] = None


class TicketDetailResponse(TicketResponse):
    history: list[TicketHistoryResponse] = []


class TicketUpdate(BaseModel):
    status: str = Field(
        pattern=(
            "^(Open|Acknowledged|Assigned|In Progress|Pending User|"
            "Pending Vendor|Escalated|Resolved|Closed|Reopened)$"
        )
    )
    note: Optional[str] = None

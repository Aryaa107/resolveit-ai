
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
    title: str
    category: str
    priority: str
    status: str

    model_config = {"from_attributes": True}


class TicketUpdate(BaseModel):
    status: str = Field(
        pattern="^(Open|Assigned|In Progress|Resolved|Closed)$"
    )
    note: Optional[str] = None

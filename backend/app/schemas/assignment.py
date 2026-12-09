
from pydantic import BaseModel, Field


class TicketAssignmentCreate(BaseModel):
    support_user_id: int = Field(gt=0)


class TicketAssignmentResponse(BaseModel):
    message: str
    ticket_id: int
    support_user_id: int

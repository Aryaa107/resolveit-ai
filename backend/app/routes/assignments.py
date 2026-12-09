
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.assignment import TicketAssignmentCreate
from app.services.auth import require_roles
from app.services.assignment import assign_ticket

router = APIRouter(
    prefix="/tickets",
    tags=["Ticket Assignment"]
)


@router.post("/{ticket_id}/assign", status_code=status.HTTP_200_OK)
def assign_ticket_endpoint(
    ticket_id: int,
    assignment_data: TicketAssignmentCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    assignment = assign_ticket(
        ticket_id=ticket_id,
        support_user_id=assignment_data.support_user_id,
        assigned_by=current_user,
        db=db
    )

    return {
        "message": "Ticket assigned successfully.",
        "ticket_id": assignment.ticket_id,
        "support_user_id": assignment.support_user_id
    }

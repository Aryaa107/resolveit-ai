
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.ticket import Ticket
from app.models.ticket_history import TicketHistory
from app.schemas.ticket import TicketCreate, TicketResponse, TicketUpdate
from app.services.auth import get_current_user, require_roles

router = APIRouter(
    prefix="/tickets",
    tags=["Incident Management"]
)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED
)
def create_ticket(
    ticket_data: TicketCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    new_ticket = Ticket(
        created_by=current_user.id,
        title=ticket_data.title.strip(),
        description=ticket_data.description.strip(),
        category=ticket_data.category.strip(),
        priority=ticket_data.priority,
        status="Open"
    )

    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)

    history_entry = TicketHistory(
        ticket_id=new_ticket.id,
        user_id=current_user.id,
        event_type="Created",
        old_value=None,
        new_value="Open",
        note="Ticket created."
    )

    db.add(history_entry)
    db.commit()

    return {
        "message": "Ticket created successfully.",
        "ticket_id": new_ticket.id
    }


@router.get("", response_model=list[TicketResponse])
def get_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Ticket)

    # Employees can view their own tickets.
    # Support users and admins can view all tickets.
    if current_user.role == "employee":
        query = query.filter(
            Ticket.created_by == current_user.id
        )

    return query.order_by(Ticket.created_at.desc()).all()


@router.patch("/{ticket_id}")
def update_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    current_user: User = Depends(
        require_roles("support", "admin")
    ),
    db: Session = Depends(get_db)
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id
    ).first()

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found."
        )

    old_status = ticket.status
    new_status = ticket_data.status

    ticket.status = new_status

    history_entry = TicketHistory(
        ticket_id=ticket.id,
        user_id=current_user.id,
        event_type="Status Updated",
        old_value=old_status,
        new_value=new_status,
        note=ticket_data.note
    )

    db.add(history_entry)
    db.commit()
    db.refresh(ticket)

    return {
        "message": "Ticket updated successfully."
    }

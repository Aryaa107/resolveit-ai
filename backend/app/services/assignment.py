
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.models.user import User
from app.models.ticket_assignment import TicketAssignment
from app.models.ticket_history import TicketHistory


def assign_ticket(
    ticket_id: int,
    support_user_id: int,
    assigned_by: User,
    db: Session
):
    # Check whether the ticket exists
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id
    ).first()

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found."
        )

    # Check whether the selected user exists
    support_user = db.query(User).filter(
        User.id == support_user_id
    ).first()

    if support_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Support user not found."
        )

    # Only support users can receive assignments
    if support_user.role != "support":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected user is not a support employee."
        )

    # Deactivate previous assignments
    db.query(TicketAssignment).filter(
        TicketAssignment.ticket_id == ticket_id,
        TicketAssignment.is_current == True
    ).update(
        {"is_current": False},
        synchronize_session=False
    )

    # Create new assignment
    new_assignment = TicketAssignment(
        ticket_id=ticket_id,
        support_user_id=support_user_id,
        assigned_by=assigned_by.id,
        is_current=True
    )

    # Update ticket status
    old_status = ticket.status
    ticket.status = "Assigned"

    # Record ticket history
    history_entry = TicketHistory(
        ticket_id=ticket_id,
        user_id=assigned_by.id,
        event_type="Ticket Assigned",
        old_value=old_status,
        new_value="Assigned",
        note=f"Ticket assigned to support user ID {support_user_id}."
    )

    try:
        db.add(new_assignment)
        db.add(history_entry)
        db.commit()
        db.refresh(new_assignment)
    except Exception:
        db.rollback()
        raise

    return new_assignment

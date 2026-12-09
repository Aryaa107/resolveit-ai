
from datetime import datetime, timezone
from sqlalchemy import and_
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.ticket import Ticket
from app.models.ticket_assignment import TicketAssignment
from app.models.ticket_history import TicketHistory
from app.models.notification import AuditLog, AuditAction
from app.schemas.ticket import (
    TicketCreate,
    TicketResponse,
    TicketDetailResponse,
    TicketUpdate,
)
from app.services.auth import get_current_user, require_roles, _create_audit_log

router = APIRouter(
    prefix="/tickets",
    tags=["Incident Management"]
)


def _current_assignment(db: Session, ticket_id: int):
    return (
        db.query(TicketAssignment)
        .filter(
            TicketAssignment.ticket_id == ticket_id,
            TicketAssignment.is_current == True,
        )
        .first()
    )


def _serialize_ticket(db: Session, ticket: Ticket) -> dict:
    assignment = _current_assignment(db, ticket.id)
    support_user = None

    if assignment is not None:
        support_user = db.query(User).filter(
            User.id == assignment.support_user_id
        ).first()

    creator = db.query(User).filter(
        User.id == ticket.created_by
    ).first()

    return {
        "id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "title": ticket.title,
        "description": ticket.description,
        "category": ticket.category,
        "priority": ticket.priority.value if hasattr(ticket.priority, 'value') else ticket.priority,
        "status": ticket.status.value if hasattr(ticket.status, 'value') else ticket.status,
        "impact": ticket.impact.value if ticket.impact and hasattr(ticket.impact, 'value') else ticket.impact,
        "urgency": ticket.urgency.value if ticket.urgency and hasattr(ticket.urgency, 'value') else ticket.urgency,
        "created_by": ticket.created_by,
        "creator_name": creator.name if creator else None,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
        "assigned_to_id": assignment.support_user_id if assignment else None,
        "assigned_to_name": support_user.name if support_user else None,
        "assigned_at": assignment.assigned_at if assignment else None,
        "due_date": ticket.due_date,
        "sla_deadline": ticket.sla_deadline,
        "resolution_date": ticket.resolution_date,
        "resolution_notes": ticket.resolution_notes,
        "department_id": ticket.department_id,
        "team_id": ticket.team_id,
        "tags": ticket.tags,
    }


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

    # Generate ticket number
    year = new_ticket.created_at.year if new_ticket.created_at else datetime.now().year
    new_ticket.ticket_number = f"RIT-{year}-{new_ticket.id:05d}"
    db.commit()

    history_entry = TicketHistory(
        ticket_id=new_ticket.id,
        user_id=current_user.id,
        event_type="Created",
        field_name="status",
        old_value=None,
        new_value="Open",
        note="Ticket created."
    )

    db.add(history_entry)
    db.commit()

    _create_audit_log(
        db, current_user.id, AuditAction.CREATE,
        resource_type="ticket", resource_id=new_ticket.id,
        new_values=f"title={new_ticket.title}, category={new_ticket.category}, priority={new_ticket.priority}"
    )

    return {
        "message": "Ticket created successfully.",
        "ticket_id": new_ticket.id,
        "ticket_number": new_ticket.ticket_number
    }


@router.get("", response_model=list[TicketResponse])
def get_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    department_id: int | None = None,
    team_id: int | None = None,
    assigned_to_id: int | None = None,
    search: str | None = None,
):
    query = db.query(Ticket)

    # Employees can view their own tickets.
    # Support users and admins can view all tickets.
    if current_user.role == "employee":
        query = query.filter(
            Ticket.created_by == current_user.id
        )
    elif current_user.role == "support":
        # Support can see tickets assigned to them or their team, plus unassigned
        query = query.filter(
            (Ticket.assignments.any(and_(TicketAssignment.support_user_id == current_user.id, TicketAssignment.is_current == True))) |
            (Ticket.team_id == current_user.team_id) |
            (Ticket.status == "Open") |
            (Ticket.created_by == current_user.id)
        )

    # Apply filters
    if status:
        query = query.filter(Ticket.status == status)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if category:
        query = query.filter(Ticket.category == category)
    if department_id:
        query = query.filter(Ticket.department_id == department_id)
    if team_id:
        query = query.filter(Ticket.team_id == team_id)
    if assigned_to_id:
        query = query.filter(Ticket.assignments.any(and_(TicketAssignment.support_user_id == assigned_to_id, TicketAssignment.is_current == True)))
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (Ticket.title.ilike(search_term)) |
            (Ticket.description.ilike(search_term)) |
            (Ticket.ticket_number.ilike(search_term))
        )

    tickets = query.order_by(Ticket.created_at.desc()).offset(skip).limit(limit).all()

    return [_serialize_ticket(db, ticket) for ticket in tickets]


@router.get("/agents")
def get_support_agents(
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db)
):
    """List support staff who can receive ticket assignments."""
    agents = (
        db.query(User)
        .filter(User.role == "support", User.is_active == True)
        .order_by(User.name.asc())
        .all()
    )

    return [
        {"id": agent.id, "name": agent.name, "email": agent.email, "team_id": agent.team_id}
        for agent in agents
    ]


@router.get("/activity")
def get_activity_feed(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 12,
):
    """Recent ticket history events visible to the current user."""
    query = db.query(TicketHistory).join(
        Ticket, Ticket.id == TicketHistory.ticket_id
    )

    if current_user.role == "employee":
        query = query.filter(Ticket.created_by == current_user.id)

    events = query.order_by(TicketHistory.created_at.desc()).limit(limit).all()

    results = []
    for event in events:
        user = db.query(User).filter(User.id == event.user_id).first()
        ticket = db.query(Ticket).filter(Ticket.id == event.ticket_id).first()
        results.append({
            "id": event.id,
            "ticket_id": event.ticket_id,
            "ticket_title": ticket.title if ticket else None,
            "event_type": event.event_type,
            "field_name": event.field_name,
            "old_value": event.old_value,
            "new_value": event.new_value,
            "note": event.note,
            "created_at": event.created_at,
            "user_name": user.name if user else None,
        })

    return results


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
def get_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found."
        )

    if current_user.role == "employee" and ticket.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this ticket."
        )

    data = _serialize_ticket(db, ticket)

    history_rows = (
        db.query(TicketHistory)
        .filter(TicketHistory.ticket_id == ticket_id)
        .order_by(TicketHistory.created_at.asc())
        .all()
    )

    history = []
    for row in history_rows:
        user = db.query(User).filter(User.id == row.user_id).first()
        history.append({
            "id": row.id,
            "event_type": row.event_type,
            "field_name": row.field_name,
            "old_value": row.old_value,
            "new_value": row.new_value,
            "note": row.note,
            "created_at": row.created_at,
            "user_name": user.name if user else None,
        })

    data["history"] = history
    return data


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

    old_status = ticket.status.value if hasattr(ticket.status, 'value') else ticket.status
    new_status = ticket_data.status

    # Validate status transition
    valid_transitions = {
        "Open": ["Assigned", "Acknowledged", "Closed"],
        "Acknowledged": ["Assigned", "In Progress", "Open"],
        "Assigned": ["In Progress", "Acknowledged", "Open", "Escalated"],
        "In Progress": ["Pending User", "Pending Vendor", "Resolved", "Escalated", "Assigned"],
        "Pending User": ["In Progress", "Resolved", "Escalated"],
        "Pending Vendor": ["In Progress", "Resolved", "Escalated"],
        "Escalated": ["In Progress", "Assigned", "Resolved"],
        "Resolved": ["Closed", "Reopened"],
        "Closed": ["Reopened"],
        "Reopened": ["Assigned", "In Progress", "Open"],
    }

    if new_status not in valid_transitions.get(old_status, []):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status transition from {old_status} to {new_status}."
        )

    ticket.status = new_status

    # Set resolution date if resolving
    if new_status in ["Resolved", "Closed"] and not ticket.resolution_date:
        ticket.resolution_date = datetime.now(timezone.utc)
        if ticket_data.note:
            ticket.resolution_notes = ticket_data.note

    history_entry = TicketHistory(
        ticket_id=ticket.id,
        user_id=current_user.id,
        event_type="Status Updated",
        field_name="status",
        old_value=old_status,
        new_value=new_status,
        note=ticket_data.note
    )

    db.add(history_entry)
    db.commit()
    db.refresh(ticket)

    _create_audit_log(
        db, current_user.id, AuditAction.TICKET_STATUS_CHANGE,
        resource_type="ticket", resource_id=ticket.id,
        old_values=old_status, new_values=new_status
    )

    return {
        "message": "Ticket updated successfully."
    }

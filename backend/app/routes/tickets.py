# ResolveIT AI - Incident Management (Ticket) routes
#
# College Edition: exactly six ticket operations are exposed through this router
# (POST /tickets, GET /tickets, GET /tickets/agents, GET /tickets/activity,
# GET /tickets/{ticket_id}, PATCH /tickets/{ticket_id}). Ticket assignment lives
# in ``app.routes.assignments`` (POST /tickets/{ticket_id}/assign) and is not
# duplicated here, to keep the project within its 16-operation API limit.

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.ticket_assignment import TicketAssignment
from app.models.ticket_history import TicketHistory
from app.models.notification import AuditAction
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


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _enum_value(value):
    """Return an enum's value ("Open") instead of its repr ("TicketStatus.OPEN").

    Python 3.11+ changed ``str()`` for enum subclasses; every response field and
    every comparison against the database must use the plain value.
    """
    if isinstance(value, Enum):
        return value.value
    return value


def _to_enum(enum_cls, value):
    """Convert a plain string from the schema into the matching model enum.

    Accepts both "In Progress" and "IN_PROGRESS" style member names so callers
    cannot accidentally write an invalid enum value into the database.
    """
    if value is None or isinstance(value, enum_cls):
        return value

    text = str(value).strip()
    for member in enum_cls:
        if member.value == text or member.name == text:
            return member

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Invalid value '{value}' for {enum_cls.__name__}."
    )


def _current_assignment(db: Session, ticket_id: int) -> Optional[TicketAssignment]:
    return (
        db.query(TicketAssignment)
        .filter(
            TicketAssignment.ticket_id == ticket_id,
            TicketAssignment.is_current == True,  # noqa: E712 - SQL boolean comparison
        )
        .first()
    )


def _serialize_ticket(db: Session, ticket: Ticket) -> dict:
    """Shape a Ticket into the JSON contract the frontend expects."""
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
        "priority": _enum_value(ticket.priority),
        "status": _enum_value(ticket.status),
        "impact": _enum_value(ticket.impact),
        "urgency": _enum_value(ticket.urgency),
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


def _visible_ticket_query(db: Session, current_user: User):
    """Base query with role-based visibility.

    - employee : only tickets they created
    - support  : tickets assigned to them, their team's tickets, unassigned
                 "Open" tickets and tickets they created
    - admin    : everything
    """
    query = db.query(Ticket)

    if current_user.role == "employee":
        query = query.filter(Ticket.created_by == current_user.id)
    elif current_user.role == "support":
        visibility = [
            Ticket.assignments.any(and_(
                TicketAssignment.support_user_id == current_user.id,
                TicketAssignment.is_current == True,  # noqa: E712
            )),
            Ticket.status == TicketStatus.OPEN,
            Ticket.created_by == current_user.id,
        ]
        if current_user.team_id is not None:
            visibility.append(Ticket.team_id == current_user.team_id)
        query = query.filter(or_(*visibility))

    return query


# ---------------------------------------------------------------------------
# Ticket number generation (works on SQLite and PostgreSQL)
# ---------------------------------------------------------------------------

def _generate_unique_ticket_number(db: Session, year: int) -> str:
    """Return a ``RIT-<year>-<sequence>`` number that is not yet used.

    The sequence is derived from the highest existing ticket id using
    ordinary SQLAlchemy queries only - no ``nextval``/``pg_get_serial_sequence``
    and no PostgreSQL-only SQL - so the same code path works on the local
    SQLite database and on the deployed PostgreSQL database.

    The number is produced *before* the INSERT so the ``ticket_number``
    NOT NULL / UNIQUE column is never left empty. If a concurrent request
    claims the same number first, ``IntegrityError`` is raised and handled by
    the caller, which retries with the next number.
    """
    last_id = db.query(Ticket.id).order_by(Ticket.id.desc()).limit(1).scalar()
    next_sequence = (last_id or 0) + 1

    while True:
        candidate = f"RIT-{year}-{next_sequence:05d}"
        exists = db.query(Ticket.id).filter(
            Ticket.ticket_number == candidate
        ).first()
        if exists is None:
            return candidate
        next_sequence += 1


# ---------------------------------------------------------------------------
# POST /tickets - create ticket
# ---------------------------------------------------------------------------

@router.post(
    "",
    status_code=status.HTTP_201_CREATED
)
def create_ticket(
    ticket_data: TicketCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new incident ticket for the authenticated user."""
    priority = _to_enum(TicketPriority, ticket_data.priority)

    year = datetime.now(timezone.utc).year
    new_ticket = None

    # A unique ticket_number is required before the INSERT. The unique index
    # protects against races; retry a few times if another request wins.
    for _attempt in range(5):
        new_ticket = Ticket(
            ticket_number=_generate_unique_ticket_number(db, year),
            created_by=current_user.id,
            title=ticket_data.title.strip(),
            description=ticket_data.description.strip(),
            category=ticket_data.category.strip(),
            priority=priority,
            status=TicketStatus.OPEN,
        )

        try:
            db.add(new_ticket)
            db.flush()  # INSERT + assign the database-generated id

            db.add(TicketHistory(
                ticket_id=new_ticket.id,
                user_id=current_user.id,
                event_type="Created",
                field_name="status",
                old_value=None,
                new_value=TicketStatus.OPEN.value,
                note="Ticket created."
            ))
            db.commit()
            break

        except IntegrityError:
            # Ticket number (or another unique column) collided - start over.
            db.rollback()
            new_ticket = None
            continue

        except Exception:
            db.rollback()
            raise

    if new_ticket is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not generate a unique ticket number. Please try again."
        )

    db.refresh(new_ticket)

    _create_audit_log(
        db, current_user.id, AuditAction.CREATE,
        resource_type="ticket", resource_id=new_ticket.id,
        new_values=(
            f"ticket_number={new_ticket.ticket_number}, "
            f"title={new_ticket.title}, "
            f"category={new_ticket.category}, "
            f"priority={_enum_value(new_ticket.priority)}"
        )
    )

    return {
        "message": "Ticket created successfully.",
        "ticket_id": new_ticket.id,
        "ticket_number": new_ticket.ticket_number
    }


# ---------------------------------------------------------------------------
# GET /tickets - list & filter tickets
# ---------------------------------------------------------------------------

@router.get("", response_model=list[TicketResponse])
def get_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
    status_filter: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = None,
    category: Optional[str] = None,
    department_id: Optional[int] = None,
    team_id: Optional[int] = None,
    assigned_to_id: Optional[int] = None,
    search: Optional[str] = None,
):
    """List tickets visible to the current user, newest first, with filters."""
    query = _visible_ticket_query(db, current_user)

    # Filters (plain strings are accepted for enum columns via .value)
    if status_filter:
        query = query.filter(Ticket.status == _to_enum(TicketStatus, status_filter))
    if priority:
        query = query.filter(Ticket.priority == _to_enum(TicketPriority, priority))
    if category:
        query = query.filter(Ticket.category == category)
    if department_id:
        query = query.filter(Ticket.department_id == department_id)
    if team_id:
        query = query.filter(Ticket.team_id == team_id)
    if assigned_to_id:
        query = query.filter(Ticket.assignments.any(and_(
            TicketAssignment.support_user_id == assigned_to_id,
            TicketAssignment.is_current == True,  # noqa: E712
        )))
    if search:
        search_term = f"%{search.strip()}%"
        query = query.filter(or_(
            Ticket.title.ilike(search_term),
            Ticket.description.ilike(search_term),
            Ticket.ticket_number.ilike(search_term),
        ))

    tickets = (
        query.order_by(Ticket.created_at.desc())
        .offset(max(skip, 0))
        .limit(max(min(limit, 200), 1))
        .all()
    )

    return [_serialize_ticket(db, ticket) for ticket in tickets]


# ---------------------------------------------------------------------------
# GET /tickets/agents - list support agents
#
# NOTE: must stay declared before GET /tickets/{ticket_id} so the literal
# path is matched instead of being captured as a ticket_id.
# ---------------------------------------------------------------------------

@router.get("/agents")
def get_support_agents(
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db)
):
    """List active support staff who can receive ticket assignments."""
    agents = (
        db.query(User)
        .filter(User.role == "support", User.is_active == True)  # noqa: E712
        .order_by(User.name.asc())
        .all()
    )

    return [
        {
            "id": agent.id,
            "name": agent.name,
            "email": agent.email,
            "team_id": agent.team_id,
        }
        for agent in agents
    ]


# ---------------------------------------------------------------------------
# GET /tickets/activity - activity feed
# ---------------------------------------------------------------------------

@router.get("/activity")
def get_activity_feed(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 12,
):
    """Recent ticket history events visible to the current user."""
    limit = max(min(limit, 100), 1)

    query = db.query(TicketHistory).join(
        Ticket, Ticket.id == TicketHistory.ticket_id
    )

    if current_user.role == "employee":
        query = query.filter(Ticket.created_by == current_user.id)
    elif current_user.role == "support":
        query = query.filter(or_(
            Ticket.assignments.any(and_(
                TicketAssignment.support_user_id == current_user.id,
                TicketAssignment.is_current == True,  # noqa: E712
            )),
            Ticket.status == TicketStatus.OPEN,
            Ticket.created_by == current_user.id,
            Ticket.team_id == current_user.team_id,
        ))

    events = (
        query.order_by(TicketHistory.created_at.desc())
        .limit(limit)
        .all()
    )

    user_ids = {event.user_id for event in events if event.user_id}
    users = (
        {user.id: user for user in db.query(User).filter(User.id.in_(user_ids)).all()}
        if user_ids else {}
    )

    ticket_ids = {event.ticket_id for event in events if event.ticket_id}
    tickets = (
        {ticket.id: ticket for ticket in db.query(Ticket).filter(Ticket.id.in_(ticket_ids)).all()}
        if ticket_ids else {}
    )

    results = []
    for event in events:
        user = users.get(event.user_id)
        ticket = tickets.get(event.ticket_id)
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


# ---------------------------------------------------------------------------
# GET /tickets/{ticket_id} - ticket details + history
# ---------------------------------------------------------------------------

@router.get("/{ticket_id}", response_model=TicketDetailResponse)
def get_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return a single ticket with its full history timeline."""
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
        .order_by(TicketHistory.created_at.asc(), TicketHistory.id.asc())
        .all()
    )

    user_ids = {row.user_id for row in history_rows if row.user_id}
    users = (
        {user.id: user for user in db.query(User).filter(User.id.in_(user_ids)).all()}
        if user_ids else {}
    )

    history = []
    for row in history_rows:
        user = users.get(row.user_id)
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


# ---------------------------------------------------------------------------
# PATCH /tickets/{ticket_id} - update ticket status
# ---------------------------------------------------------------------------

@router.patch("/{ticket_id}")
def update_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db)
):
    """Update a ticket's status (support/admin only) and record it in history."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found."
        )

    old_status = _enum_value(ticket.status)
    new_status_enum = _to_enum(TicketStatus, ticket_data.status)
    new_status = _enum_value(new_status_enum)

    if new_status == old_status:
        # Nothing changed - keep the request idempotent.
        return {"message": "Ticket status is already up to date."}

    valid_transitions = {
        "Open": ["Acknowledged", "Assigned", "In Progress", "Resolved", "Closed"],
        "Acknowledged": ["Assigned", "In Progress", "Resolved", "Open", "Closed"],
        "Assigned": ["Acknowledged", "In Progress", "Resolved", "Open", "Escalated", "Closed"],
        "In Progress": ["Pending User", "Pending Vendor", "Resolved", "Escalated", "Assigned", "Closed"],
        "Pending User": ["In Progress", "Resolved", "Escalated", "Closed"],
        "Pending Vendor": ["In Progress", "Resolved", "Escalated", "Closed"],
        "Escalated": ["In Progress", "Assigned", "Resolved", "Closed"],
        "Resolved": ["Closed", "Reopened", "In Progress"],
        "Closed": ["Reopened"],
        "Reopened": ["Assigned", "In Progress", "Open", "Resolved"],
    }

    if new_status not in valid_transitions.get(old_status, []):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status transition from {old_status} to {new_status}."
        )

    try:
        ticket.status = new_status_enum

        # Stamp resolution information when the ticket is resolved or closed.
        if new_status in ("Resolved", "Closed"):
            if ticket.resolution_date is None:
                ticket.resolution_date = datetime.now(timezone.utc)
            if ticket_data.note:
                ticket.resolution_notes = ticket_data.note

        db.add(TicketHistory(
            ticket_id=ticket.id,
            user_id=current_user.id,
            event_type="Status Updated",
            field_name="status",
            old_value=old_status,
            new_value=new_status,
            note=ticket_data.note
        ))

        db.commit()
        db.refresh(ticket)

    except Exception:
        db.rollback()
        raise

    _create_audit_log(
        db, current_user.id, AuditAction.TICKET_STATUS_CHANGE,
        resource_type="ticket", resource_id=ticket.id,
        old_values=old_status, new_values=new_status
    )

    return {
        "message": "Ticket updated successfully.",
        "ticket_id": ticket.id,
        "status": _enum_value(ticket.status),
    }

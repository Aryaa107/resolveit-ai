import csv
import io
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, or_

from app.database import get_db
from app.models.user import User
from app.models.ticket import Ticket
from app.models.ticket_assignment import TicketAssignment
from app.models.sla import SLATracker
from app.services.auth import get_current_user, require_roles

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics & Reporting"]
)


def _enum_value(value) -> str:
    """Return the enum *value* ("Open") rather than its repr ("TicketStatus.OPEN").

    Python 3.11+ changed ``str()`` for ``enum.StrEnum`` subclasses, so
    ``str(TicketStatus.OPEN)`` yields ``"TicketStatus.OPEN"`` and the raw
    identifier leaked into API responses and dashboard labels.
    """
    return value.value if hasattr(value, "value") else str(value)


def _build_base_query(db: Session, current_user: User, start_date: datetime = None, end_date: datetime = None, department_id: int = None, team_id: int = None):
    """Build base ticket query with role-based filtering."""
    query = db.query(Ticket)
    
    if current_user.role == "employee":
        query = query.filter(Ticket.created_by == current_user.id)
    elif current_user.role == "support":
        query = query.filter(
            or_(
                Ticket.assignments.any(and_(
                    TicketAssignment.support_user_id == current_user.id,
                    TicketAssignment.is_current == True
                )),
                Ticket.team_id == current_user.team_id,
                Ticket.status == "Open",
                Ticket.created_by == current_user.id
            )
        )
    # Admin sees all tickets
    
    if start_date:
        query = query.filter(Ticket.created_at >= start_date)
    if end_date:
        query = query.filter(Ticket.created_at <= end_date)
    if department_id:
        query = query.filter(Ticket.department_id == department_id)
    if team_id:
        query = query.filter(Ticket.team_id == team_id)
    
    return query


@router.get("/summary")
def get_analytics_summary(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    department_id: Optional[int] = None,
    team_id: Optional[int] = None
):
    """Get analytics summary with filters."""
    query = _build_base_query(db, current_user, start_date, end_date, department_id, team_id)
    
    total_tickets = query.count()
    
    status_counts = (
        query.with_entities(Ticket.status, func.count(Ticket.id))
        .group_by(Ticket.status)
        .all()
    )
    
    priority_counts = (
        query.with_entities(Ticket.priority, func.count(Ticket.id))
        .group_by(Ticket.priority)
        .all()
    )
    
    category_counts = (
        query.with_entities(Ticket.category, func.count(Ticket.id))
        .group_by(Ticket.category)
        .all()
    )
    
    resolved_tickets = query.filter(Ticket.status == "Resolved").count()
    
    resolution_rate = (
        round((resolved_tickets / total_tickets) * 100, 2)
        if total_tickets > 0 else 0
    )
    
    return {
        "total_tickets": total_tickets,
        "resolved_tickets": resolved_tickets,
        "resolution_rate_percentage": resolution_rate,
        "tickets_by_status": {
            _enum_value(status): count for status, count in status_counts
        },
        "tickets_by_priority": {
            _enum_value(priority): count for priority, count in priority_counts
        },
        "tickets_by_category": {
            category: count for category, count in category_counts
        }
    }


@router.get("/dashboard/employee")
def get_employee_dashboard(
    current_user: User = Depends(require_roles("employee")),
    db: Session = Depends(get_db)
):
    """Employee dashboard - my tickets only."""
    my_tickets = db.query(Ticket).filter(Ticket.created_by == current_user.id)
    
    return {
        "my_open_tickets": my_tickets.filter(Ticket.status.in_(["Open", "Acknowledged", "Assigned", "In Progress", "Pending User", "Pending Vendor", "Escalated"])).count(),
        "my_resolved_tickets": my_tickets.filter(Ticket.status == "Resolved").count(),
        "my_closed_tickets": my_tickets.filter(Ticket.status == "Closed").count(),
        "pending_responses": my_tickets.filter(Ticket.status.in_(["Pending User"])).count(),
        "recent_tickets": [
            {
                "id": t.id,
                "ticket_number": t.ticket_number,
                "title": t.title,
                "status": _enum_value(t.status),
                "priority": _enum_value(t.priority),
                "created_at": t.created_at
            }
            for t in my_tickets.order_by(desc(Ticket.created_at)).limit(10).all()
        ],
        "ticket_trends_week": _get_weekly_trends(db, current_user.id)
    }


@router.get("/dashboard/support")
def get_support_dashboard(
    current_user: User = Depends(require_roles("support")),
    db: Session = Depends(get_db)
):
    """Support agent dashboard - assigned and team tickets."""
    # My assigned tickets
    my_assigned = db.query(Ticket).join(TicketAssignment, and_(
        TicketAssignment.ticket_id == Ticket.id,
        TicketAssignment.support_user_id == current_user.id,
        TicketAssignment.is_current == True
    ))
    
    # Team tickets (unassigned)
    team_unassigned = db.query(Ticket).filter(
        Ticket.team_id == current_user.team_id,
        ~Ticket.assignments.any(TicketAssignment.is_current == True)
    ) if current_user.team_id else db.query(Ticket).filter(False)
    
    # All tickets I can see
    my_visible = db.query(Ticket).filter(
        or_(
            Ticket.assignments.any(and_(
                TicketAssignment.support_user_id == current_user.id,
                TicketAssignment.is_current == True
            )),
            Ticket.team_id == current_user.team_id,
            Ticket.status == "Open",
            Ticket.created_by == current_user.id
        )
    )
    
    return {
        "my_assigned_open": my_assigned.filter(Ticket.status.in_(["Open", "Acknowledged", "Assigned", "In Progress", "Pending User", "Pending Vendor", "Escalated"])).count(),
        "my_assigned_resolved": my_assigned.filter(Ticket.status == "Resolved").count(),
        "team_unassigned": team_unassigned.count(),
        "high_priority": my_visible.filter(Ticket.priority.in_(["High", "Critical"])).count(),
        "sla_approaching": _get_sla_approaching(db, current_user.id),
        "sla_breached": _get_sla_breached(db, current_user.id),
        "pending_user_response": my_visible.filter(Ticket.status == "Pending User").count(),
        "recently_resolved": [
            {
                "id": t.id,
                "ticket_number": t.ticket_number,
                "title": t.title,
                "priority": _enum_value(t.priority),
                "resolution_date": t.resolution_date
            }
            for t in my_assigned.filter(Ticket.status == "Resolved").order_by(desc(Ticket.resolution_date)).limit(5).all()
        ],
        "workload": _get_agent_workload(db, current_user.id),
        "my_tickets": [
            {
                "id": t.id,
                "ticket_number": t.ticket_number,
                "title": t.title,
                "status": _enum_value(t.status),
                "priority": _enum_value(t.priority),
                "sla_deadline": t.sla_deadline
            }
            for t in my_assigned.filter(Ticket.status.in_(["Open", "Acknowledged", "Assigned", "In Progress", "Pending User", "Pending Vendor", "Escalated"])).order_by(Ticket.sla_deadline.asc().nullslast()).limit(10).all()
        ]
    }


@router.get("/dashboard/admin")
def get_admin_dashboard(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    department_id: Optional[int] = None,
    team_id: Optional[int] = None
):
    """Admin/IT Manager dashboard - organization-wide metrics."""
    query = _build_base_query(db, current_user, start_date, end_date, department_id, team_id)
    
    total_tickets = query.count()
    open_tickets = query.filter(Ticket.status.in_(["Open", "Acknowledged", "Assigned", "In Progress", "Pending User", "Pending Vendor", "Escalated"])).count()
    resolved_tickets = query.filter(Ticket.status == "Resolved").count()
    critical_tickets = query.filter(Ticket.priority == "Critical").count()
    
    # SLA compliance
    sla_compliance = _get_sla_compliance(db, query)
    
    # Average response/resolution times
    avg_times = _get_average_times(db, query)
    
    # Distribution by department
    dept_dist = query.with_entities(Ticket.department_id, func.count(Ticket.id)).group_by(Ticket.department_id).all()
    dept_names = {}
    from app.models.user import Department
    depts = db.query(Department).filter(Department.id.in_([d[0] for d in dept_dist if d[0]])).all()
    for d in depts:
        dept_names[d.id] = d.name
    
    return {
        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "resolved_tickets": resolved_tickets,
        "critical_tickets": critical_tickets,
        "avg_response_time_minutes": avg_times["avg_response"],
        "avg_resolution_time_minutes": avg_times["avg_resolution"],
        "sla_compliance_percentage": sla_compliance["percentage"],
        "tickets_by_status": {_enum_value(s): c for s, c in query.with_entities(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status).all()},
        "tickets_by_priority": {_enum_value(p): c for p, c in query.with_entities(Ticket.priority, func.count(Ticket.id)).group_by(Ticket.priority).all()},
        "tickets_by_category": {c: c for c, c in query.with_entities(Ticket.category, func.count(Ticket.id)).group_by(Ticket.category).all()},
        "tickets_by_department": {dept_names.get(did, "Unknown"): c for did, c in dept_dist},
        "agent_workload": _get_all_agents_workload(db),
        "ticket_trends": _get_weekly_trends(db, None, start_date, end_date)
    }


@router.get("/reports/tickets")
def export_tickets_report(
    current_user: User = Depends(require_roles("admin", "support")),
    db: Session = Depends(get_db),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    department_id: Optional[int] = None,
    team_id: Optional[int] = None,
    format: str = Query("csv", pattern="^(csv|json)$")
):
    """Export tickets report as CSV or JSON."""
    query = _build_base_query(db, current_user, start_date, end_date, department_id, team_id)
    
    if status:
        query = query.filter(Ticket.status == status)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if category:
        query = query.filter(Ticket.category == category)
    
    tickets = query.order_by(Ticket.created_at.desc()).all()
    
    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Ticket Number", "Title", "Description", "Category", "Priority", "Status",
            "Created By", "Assigned To", "Department", "Team",
            "Created At", "Updated At", "Due Date", "SLA Deadline",
            "Resolution Date", "Resolution Notes", "Tags"
        ])
        
        for t in tickets:
            assignment = db.query(TicketAssignment).filter(
                TicketAssignment.ticket_id == t.id,
                TicketAssignment.is_current == True
            ).first()
            creator = db.query(User).filter(User.id == t.created_by).first()
            assignee = db.query(User).filter(User.id == assignment.support_user_id).first() if assignment else None
            dept = db.query(User).filter(User.id == t.department_id).first() if t.department_id else None
            team = db.query(User).filter(User.id == t.team_id).first() if t.team_id else None
            
            writer.writerow([
                t.ticket_number,
                t.title,
                t.description,
                t.category,
                _enum_value(t.priority),
                _enum_value(t.status),
                creator.name if creator else "",
                assignee.name if assignee else "",
                dept.name if dept else "",
                team.name if team else "",
                t.created_at.isoformat() if t.created_at else "",
                t.updated_at.isoformat() if t.updated_at else "",
                t.due_date.isoformat() if t.due_date else "",
                t.sla_deadline.isoformat() if t.sla_deadline else "",
                t.resolution_date.isoformat() if t.resolution_date else "",
                t.resolution_notes or "",
                t.tags or ""
            ])
        
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=tickets_report_{datetime.now().strftime('%Y%m%d')}.csv"}
        )
    
    # JSON format
    return [
        {
            "ticket_number": t.ticket_number,
            "title": t.title,
            "category": t.category,
            "priority": _enum_value(t.priority),
            "status": _enum_value(t.status),
            "created_by": creator.name if (creator := db.query(User).filter(User.id == t.created_by).first()) else None,
            "assigned_to": assignee.name if (assignee := db.query(User).filter(User.id == (db.query(TicketAssignment).filter(TicketAssignment.ticket_id == t.id, TicketAssignment.is_current == True).first() or {}).support_user_id).first()) else None,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "resolution_date": t.resolution_date.isoformat() if t.resolution_date else None
        }
        for t in tickets
    ]


@router.get("/reports/sla")
def export_sla_report(
    current_user: User = Depends(require_roles("admin", "support")),
    db: Session = Depends(get_db),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    department_id: Optional[int] = None,
    team_id: Optional[int] = None,
    format: str = Query("csv", pattern="^(csv|json)$")
):
    """Export SLA compliance report."""
    query = _build_base_query(db, current_user, start_date, end_date, department_id, team_id)
    
    trackers = db.query(SLATracker).join(Ticket, SLATracker.ticket_id == Ticket.id).filter(
        Ticket.id.in_([t.id for t in query.all()])
    ).all()
    
    total = len(trackers)
    met = sum(1 for t in trackers if not t.is_response_breached and not t.is_resolution_breached)
    breached = total - met
    
    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Ticket Number", "Title", "Priority", "Response Due", "Resolution Due",
            "First Response", "Response Breached", "Resolution Breached",
            "Escalation Level", "Compliance"
        ])
        
        for tracker in trackers:
            ticket = db.query(Ticket).filter(Ticket.id == tracker.ticket_id).first()
            compliance = "Met" if not tracker.is_response_breached and not tracker.is_resolution_breached else "Breached"
            writer.writerow([
                ticket.ticket_number if ticket else "",
                ticket.title if ticket else "",
                _enum_value(ticket.priority) if ticket else "",
                tracker.response_due_at.isoformat() if tracker.response_due_at else "",
                tracker.resolution_due_at.isoformat() if tracker.resolution_due_at else "",
                tracker.first_response_at.isoformat() if tracker.first_response_at else "",
                "Yes" if tracker.is_response_breached else "No",
                "Yes" if tracker.is_resolution_breached else "No",
                tracker.escalation_level,
                compliance
            ])
        
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=sla_report_{datetime.now().strftime('%Y%m%d')}.csv"}
        )
    
    return {
        "total": total,
        "sla_met": met,
        "sla_breached": breached,
        "compliance_percentage": round((met / total) * 100, 2) if total > 0 else 0,
        "details": [
            {
                "ticket_number": db.query(Ticket).filter(Ticket.id == t.ticket_id).first().ticket_number,
                "compliance": "Met" if not t.is_response_breached and not t.is_resolution_breached else "Breached"
            }
            for t in trackers
        ]
    }


# Helper functions
def _get_weekly_trends(db: Session, user_id: int = None, start_date: datetime = None, end_date: datetime = None) -> List[dict]:
    """Get weekly ticket creation trends."""
    if not end_date:
        end_date = datetime.now(timezone.utc)
    if not start_date:
        start_date = end_date - timedelta(days=30)
    
    query = db.query(
        func.date(Ticket.created_at).label("date"),
        func.count(Ticket.id).label("count")
    ).filter(
        Ticket.created_at >= start_date,
        Ticket.created_at <= end_date
    )
    
    if user_id:
        query = query.filter(Ticket.created_by == user_id)
    
    results = query.group_by(func.date(Ticket.created_at)).order_by(func.date(Ticket.created_at)).all()
    
    return [{"date": str(r.date), "count": r.count} for r in results]


def _get_sla_approaching(db: Session, user_id: int) -> int:
    """Get count of tickets with SLA approaching deadline (within 25%)."""
    from app.models.sla import SLATracker
    from sqlalchemy import and_
    
    now = datetime.now(timezone.utc)
    trackers = db.query(SLATracker).join(Ticket).filter(
        Ticket.assignments.any(and_(
            TicketAssignment.support_user_id == user_id,
            TicketAssignment.is_current == True
        )),
        SLATracker.is_resolution_breached == False,
        SLATracker.resolution_due_at.isnot(None),
        SLATracker.resolution_due_at > now
    ).all()
    
    count = 0
    for t in trackers:
        if t.resolution_due_at:
            # Ensure timezone-aware datetimes
            due_at = t.resolution_due_at
            if due_at.tzinfo is None:
                due_at = due_at.replace(tzinfo=timezone.utc)
            created_at = t.ticket.created_at if t.ticket else now
            if created_at and created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            
            total_duration = (due_at - created_at).total_seconds()
            remaining = (due_at - now).total_seconds()
            if total_duration > 0 and remaining / total_duration < 0.25:
                count += 1
    
    return count


def _get_sla_breached(db: Session, user_id: int) -> int:
    """Get count of tickets with breached SLA."""
    from app.models.sla import SLATracker
    from sqlalchemy import and_
    
    trackers = db.query(SLATracker).join(Ticket).filter(
        Ticket.assignments.any(and_(
            TicketAssignment.support_user_id == user_id,
            TicketAssignment.is_current == True
        )),
        or_(
            SLATracker.is_response_breached == True,
            SLATracker.is_resolution_breached == True
        )
    ).all()
    
    return len(trackers)


def _get_agent_workload(db: Session, user_id: int) -> dict:
    """Get workload metrics for an agent."""
    from app.models.ticket_assignment import TicketAssignment
    from sqlalchemy import and_
    
    assigned = db.query(TicketAssignment).filter(
        TicketAssignment.support_user_id == user_id,
        TicketAssignment.is_current == True
    ).count()
    
    # Resolved this month
    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    resolved = db.query(Ticket).join(TicketAssignment, and_(
        TicketAssignment.ticket_id == Ticket.id,
        TicketAssignment.support_user_id == user_id
    )).filter(
        Ticket.status == "Resolved",
        Ticket.resolution_date >= month_start
    ).count()
    
    return {
        "currently_assigned": assigned,
        "resolved_this_month": resolved,
        "capacity_utilization": min(assigned / 10 * 100, 100)  # Assuming 10 tickets is full capacity
    }


def _get_all_agents_workload(db: Session) -> List[dict]:
    """Get workload for all support agents."""
    agents = db.query(User).filter(User.role == "support", User.is_active == True).all()
    return [
        {
            "id": agent.id,
            "name": agent.name,
            "email": agent.email,
            "team_id": agent.team_id,
            **_get_agent_workload(db, agent.id)
        }
        for agent in agents
    ]


def _get_sla_compliance(db: Session, base_query) -> dict:
    """Calculate SLA compliance for a query."""
    from app.models.sla import SLATracker
    
    ticket_ids = [t.id for t in base_query.all()]
    if not ticket_ids:
        return {"percentage": 0.0}
    
    trackers = db.query(SLATracker).filter(SLATracker.ticket_id.in_(ticket_ids)).all()
    
    total = len(trackers)
    if total == 0:
        return {"percentage": 0.0}
    
    met = sum(1 for t in trackers if not t.is_response_breached and not t.is_resolution_breached)
    
    return {"percentage": round((met / total) * 100, 2)}


def _get_average_times(db: Session, base_query) -> dict:
    """Calculate average response and resolution times."""
    from app.models.sla import SLATracker
    
    ticket_ids = [t.id for t in base_query.all()]
    if not ticket_ids:
        return {"avg_response": 0.0, "avg_resolution": 0.0}
    
    trackers = db.query(SLATracker).filter(
        SLATracker.ticket_id.in_(ticket_ids),
        SLATracker.first_response_at.isnot(None)
    ).all()
    
    if not trackers:
        return {"avg_response": 0.0, "avg_resolution": 0.0}
    
    response_times = []
    resolution_times = []
    
    for tracker in trackers:
        ticket = db.query(Ticket).filter(Ticket.id == tracker.ticket_id).first()
        if ticket and tracker.first_response_at:
            rt = (tracker.first_response_at - ticket.created_at).total_seconds() / 60
            response_times.append(rt)
        if ticket and tracker.resolution_due_at:
            res_t = (tracker.resolution_due_at - ticket.created_at).total_seconds() / 60
            resolution_times.append(res_t)
    
    return {
        "avg_response": round(sum(response_times) / len(response_times), 2) if response_times else 0.0,
        "avg_resolution": round(sum(resolution_times) / len(resolution_times), 2) if resolution_times else 0.0
    }
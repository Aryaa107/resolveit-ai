from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_

from app.database import get_db
from app.models.user import User
from app.models.ticket import Ticket, TicketStatus, TicketPriority
from app.models.sla import SLAPolicy, SLATracker, SLAPriority
from app.models.ticket_history import TicketHistory
from app.models.notification import AuditLog, AuditAction, Notification, NotificationType, NotificationChannel
from app.schemas.sla import (
    SLAPolicyCreate,
    SLAPolicyUpdate,
    SLAPolicyResponse,
    SLATrackerResponse,
    SLAComplianceResponse,
)
from app.services.auth import get_current_user, require_roles, _create_audit_log

router = APIRouter(
    prefix="/sla",
    tags=["SLA Management"]
)


def _parse_business_days(business_days_str: str) -> List[int]:
    """Parse business days string like '1,2,3,4,5' to list of integers (1=Monday)."""
    try:
        return [int(d.strip()) for d in business_days_str.split(",") if d.strip()]
    except ValueError:
        return [1, 2, 3, 4, 5]  # Default Mon-Fri


def _is_business_hours(dt: datetime, policy: SLAPolicy) -> bool:
    """Check if a datetime falls within business hours."""
    if not policy.business_hours_only:
        return True
    
    # Check day of week (1=Monday, 7=Sunday)
    business_days = _parse_business_days(policy.business_days)
    if dt.isoweekday() not in business_days:
        return False
    
    # Check hour
    hour = dt.hour
    return policy.business_hours_start <= hour < policy.business_hours_end


def _add_business_minutes(start: datetime, minutes: int, policy: SLAPolicy) -> datetime:
    """Add business minutes to a datetime, skipping non-business hours/days."""
    if not policy.business_hours_only:
        return start + timedelta(minutes=minutes)
    
    current = start
    remaining = minutes
    business_days = _parse_business_days(policy.business_days)
    
    while remaining > 0:
        # Move to next business hour if currently outside
        while not _is_business_hours(current, policy):
            # Move to next day at business start
            current = current.replace(
                hour=policy.business_hours_start,
                minute=0,
                second=0,
                microsecond=0
            ) + timedelta(days=1)
            # Skip weekends
            while current.isoweekday() not in business_days:
                current += timedelta(days=1)
        
        # Calculate minutes until end of business day
        end_of_day = current.replace(
            hour=policy.business_hours_end,
            minute=0,
            second=0,
            microsecond=0
        )
        minutes_until_end = int((end_of_day - current).total_seconds() / 60)
        
        if remaining <= minutes_until_end:
            current += timedelta(minutes=remaining)
            remaining = 0
        else:
            remaining -= minutes_until_end
            # Move to next business day
            current = current.replace(
                hour=policy.business_hours_start,
                minute=0,
                second=0,
                microsecond=0
            ) + timedelta(days=1)
            while current.isoweekday() not in business_days:
                current += timedelta(days=1)
    
    return current


def _get_or_create_tracker(db: Session, ticket: Ticket) -> SLATracker:
    """Get or create SLA tracker for a ticket."""
    tracker = db.query(SLATracker).filter(SLATracker.ticket_id == ticket.id).first()
    
    if not tracker:
        # Find matching policy
        policy = db.query(SLAPolicy).filter(
            SLAPolicy.priority == ticket.priority,
            SLAPolicy.is_active == True
        ).first()
        
        tracker = SLATracker(
            ticket_id=ticket.id,
            policy_id=policy.id if policy else None,
            escalation_level=0
        )
        db.add(tracker)
        db.flush()
    
    # Calculate due dates if policy exists and not set
    if tracker.policy_id and not tracker.response_due_at:
        policy = db.query(SLAPolicy).filter(SLAPolicy.id == tracker.policy_id).first()
        if policy:
            now = datetime.now(timezone.utc)
            tracker.response_due_at = _add_business_minutes(now, policy.response_time_minutes, policy)
            tracker.resolution_due_at = _add_business_minutes(now, policy.resolution_time_minutes, policy)
            db.flush()
    
    return tracker


def _check_sla_breaches(db: Session, ticket: Ticket, tracker: SLATracker):
    """Check and update SLA breach status."""
    now = datetime.now(timezone.utc)
    policy = db.query(SLAPolicy).filter(SLAPolicy.id == tracker.policy_id).first()
    
    if not policy:
        return
    
    # Check response breach
    if not tracker.is_response_breached and tracker.response_due_at:
        due_at = tracker.response_due_at
        if due_at.tzinfo is None:
            due_at = due_at.replace(tzinfo=timezone.utc)
        if now > due_at:
            tracker.is_response_breached = True
            tracker.response_breached_at = now
            tracker.escalation_level = max(tracker.escalation_level, 1)
            tracker.last_escalated_at = now
            
            # Create breach notification
            _create_sla_breach_notification(db, ticket, tracker, "response", policy)
    
    # Check resolution breach
    if not tracker.is_resolution_breached and tracker.resolution_due_at:
        due_at = tracker.resolution_due_at
        if due_at.tzinfo is None:
            due_at = due_at.replace(tzinfo=timezone.utc)
        if now > due_at:
            tracker.is_resolution_breached = True
            tracker.resolution_breached_at = now
            tracker.escalation_level = max(tracker.escalation_level, 2)
            tracker.last_escalated_at = now
            
            # Create breach notification
            _create_sla_breach_notification(db, ticket, tracker, "resolution", policy)


def _create_sla_breach_notification(db: Session, ticket: Ticket, tracker: SLATracker, breach_type: str, policy: SLAPolicy):
    """Create SLA breach notification for relevant users."""
    from app.models.notification import Notification, NotificationType, NotificationChannel
    
    notify_users = set()
    
    # Notify ticket creator
    notify_users.add(ticket.created_by)
    
    # Notify assigned support
    from app.models.ticket_assignment import TicketAssignment
    from sqlalchemy import and_
    assignment = db.query(TicketAssignment).filter(
        and_(
            TicketAssignment.ticket_id == ticket.id,
            TicketAssignment.is_current == True
        )
    ).first()
    if assignment:
        notify_users.add(assignment.support_user_id)
    
    # Notify team members
    if ticket.team_id:
        team_members = db.query(User).filter(
            User.team_id == ticket.team_id,
            User.role == "support"
        ).all()
        for member in team_members:
            notify_users.add(member.id)
    
    # Notify admins
    admins = db.query(User).filter(User.role == "admin").all()
    for admin in admins:
        notify_users.add(admin.id)
    
    breach_label = "Response" if breach_type == "response" else "Resolution"
    for user_id in notify_users:
        notification = Notification(
            user_id=user_id,
            type=NotificationType.SLA_BREACHED,
            title=f"SLA {breach_label} Breached: {ticket.ticket_number}",
            message=f"Ticket '{ticket.title}' has breached its {breach_label.lower()} SLA target.",
            ticket_id=ticket.id,
            channels=NotificationChannel.BOTH,
            actor_id=ticket.created_by
        )
        db.add(notification)


@router.post("/policies", response_model=SLAPolicyResponse, status_code=status.HTTP_201_CREATED)
def create_sla_policy(
    policy_data: SLAPolicyCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Create a new SLA policy."""
    # Check if policy for this priority already exists
    existing = db.query(SLAPolicy).filter(
        SLAPolicy.priority == policy_data.priority
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"SLA policy for {policy_data.priority} priority already exists."
        )
    
    policy = SLAPolicy(
        name=policy_data.name,
        priority=SLAPriority(policy_data.priority),
        response_time_minutes=policy_data.response_time_minutes,
        resolution_time_minutes=policy_data.resolution_time_minutes,
        business_hours_only=policy_data.business_hours_only,
        business_hours_start=policy_data.business_hours_start,
        business_hours_end=policy_data.business_hours_end,
        business_days=policy_data.business_days,
        is_active=policy_data.is_active
    )
    
    db.add(policy)
    db.commit()
    db.refresh(policy)
    
    _create_audit_log(
        db, current_user.id, AuditAction.CREATE,
        resource_type="sla_policy", resource_id=policy.id,
        new_values=f"priority={policy.priority.value}, response={policy.response_time_minutes}min, resolution={policy.resolution_time_minutes}min"
    )
    
    return SLAPolicyResponse.model_validate(policy)


@router.get("/policies", response_model=List[SLAPolicyResponse])
def list_sla_policies(
    current_user: User = Depends(require_roles("admin", "support")),
    db: Session = Depends(get_db)
):
    """List all SLA policies."""
    policies = db.query(SLAPolicy).order_by(SLAPolicy.priority).all()
    return [SLAPolicyResponse.model_validate(p) for p in policies]


@router.get("/policies/{policy_id}", response_model=SLAPolicyResponse)
def get_sla_policy(
    policy_id: int,
    current_user: User = Depends(require_roles("admin", "support")),
    db: Session = Depends(get_db)
):
    """Get a specific SLA policy."""
    policy = db.query(SLAPolicy).filter(SLAPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SLA policy not found.")
    return SLAPolicyResponse.model_validate(policy)


@router.patch("/policies/{policy_id}", response_model=SLAPolicyResponse)
def update_sla_policy(
    policy_id: int,
    policy_data: SLAPolicyUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Update an SLA policy."""
    policy = db.query(SLAPolicy).filter(SLAPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SLA policy not found.")
    
    old_values = f"response={policy.response_time_minutes}min, resolution={policy.resolution_time_minutes}min, active={policy.is_active}"
    
    if policy_data.name is not None:
        policy.name = policy_data.name
    if policy_data.response_time_minutes is not None:
        policy.response_time_minutes = policy_data.response_time_minutes
    if policy_data.resolution_time_minutes is not None:
        policy.resolution_time_minutes = policy_data.resolution_time_minutes
    if policy_data.business_hours_only is not None:
        policy.business_hours_only = policy_data.business_hours_only
    if policy_data.business_hours_start is not None:
        policy.business_hours_start = policy_data.business_hours_start
    if policy_data.business_hours_end is not None:
        policy.business_hours_end = policy_data.business_hours_end
    if policy_data.business_days is not None:
        policy.business_days = policy_data.business_days
    if policy_data.is_active is not None:
        policy.is_active = policy_data.is_active
    
    policy.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(policy)
    
    new_values = f"response={policy.response_time_minutes}min, resolution={policy.resolution_time_minutes}min, active={policy.is_active}"
    
    _create_audit_log(
        db, current_user.id, AuditAction.SLA_CONFIG_CHANGE,
        resource_type="sla_policy", resource_id=policy.id,
        old_values=old_values, new_values=new_values
    )
    
    return SLAPolicyResponse.model_validate(policy)


@router.delete("/policies/{policy_id}")
def delete_sla_policy(
    policy_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Delete an SLA policy."""
    policy = db.query(SLAPolicy).filter(SLAPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SLA policy not found.")
    
    db.delete(policy)
    db.commit()
    
    _create_audit_log(
        db, current_user.id, AuditAction.DELETE,
        resource_type="sla_policy", resource_id=policy_id
    )
    
    return {"message": "SLA policy deleted successfully."}


@router.get("/tickets/{ticket_id}/tracker", response_model=SLATrackerResponse)
def get_ticket_sla_tracker(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get SLA tracker for a ticket."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    
    # Check permissions
    if current_user.role == "employee" and ticket.created_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this ticket.")
    
    tracker = _get_or_create_tracker(db, ticket)
    _check_sla_breaches(db, ticket, tracker)
    db.commit()
    db.refresh(tracker)
    
    return SLATrackerResponse.model_validate(tracker)


@router.post("/tickets/{ticket_id}/first-response")
def record_first_response(
    ticket_id: int,
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db)
):
    """Record first response time for a ticket."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    
    tracker = _get_or_create_tracker(db, ticket)
    
    if not tracker.first_response_at:
        now = datetime.now(timezone.utc)
        tracker.first_response_at = now
        
        # Check if response was within SLA
        if tracker.response_due_at:
            # Ensure response_due_at is timezone-aware
            due_at = tracker.response_due_at
            if due_at.tzinfo is None:
                due_at = due_at.replace(tzinfo=timezone.utc)
            if now <= due_at:
                # Within SLA - good!
                pass
            else:
                # Breached
                tracker.is_response_breached = True
                tracker.response_breached_at = now
                tracker.escalation_level = max(tracker.escalation_level, 1)
                
                _create_sla_breach_notification(
                    db, ticket, tracker, "response",
                    db.query(SLAPolicy).filter(SLAPolicy.id == tracker.policy_id).first()
                )
        
        # Add to history
        history_entry = TicketHistory(
            ticket_id=ticket_id,
            user_id=current_user.id,
            event_type="First Response",
            field_name="first_response",
            old_value=None,
            new_value=tracker.first_response_at.isoformat(),
            note=f"First response recorded by {current_user.name}."
        )
        db.add(history_entry)
        
        db.commit()
        db.refresh(tracker)
        
        return {"message": "First response recorded.", "tracker": SLATrackerResponse.model_validate(tracker)}
    
    return {"message": "First response already recorded.", "tracker": SLATrackerResponse.model_validate(tracker)}


@router.get("/compliance", response_model=SLAComplianceResponse)
def get_sla_compliance(
    current_user: User = Depends(require_roles("admin", "support")),
    db: Session = Depends(get_db),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    department_id: Optional[int] = None,
    team_id: Optional[int] = None
):
    """Get SLA compliance report."""
    query = db.query(SLATracker).join(Ticket, SLATracker.ticket_id == Ticket.id)
    
    if start_date:
        query = query.filter(Ticket.created_at >= start_date)
    if end_date:
        query = query.filter(Ticket.created_at <= end_date)
    if department_id:
        query = query.filter(Ticket.department_id == department_id)
    if team_id:
        query = query.filter(Ticket.team_id == team_id)
    
    trackers = query.all()
    
    total = len(trackers)
    if total == 0:
        return SLAComplianceResponse(
            total_tickets=0,
            sla_met=0,
            sla_breached=0,
            compliance_percentage=0.0,
            avg_response_time_minutes=0.0,
            avg_resolution_time_minutes=0.0,
            by_priority={}
        )
    
    sla_met = sum(1 for t in trackers if not t.is_response_breached and not t.is_resolution_breached)
    sla_breached = total - sla_met
    
    # Calculate average response time
    response_times = []
    resolution_times = []
    by_priority = {}
    
    for tracker in trackers:
        ticket = db.query(Ticket).filter(Ticket.id == tracker.ticket_id).first()
        if not ticket:
            continue
        
        priority = ticket.priority.value if hasattr(ticket.priority, 'value') else str(ticket.priority)
        
        if priority not in by_priority:
            by_priority[priority] = {"total": 0, "met": 0, "breached": 0}
        by_priority[priority]["total"] += 1
        if not tracker.is_response_breached and not tracker.is_resolution_breached:
            by_priority[priority]["met"] += 1
        else:
            by_priority[priority]["breached"] += 1
        
        if tracker.first_response_at and ticket.created_at:
            rt = (tracker.first_response_at - ticket.created_at).total_seconds() / 60
            response_times.append(rt)
        
        if tracker.resolution_due_at and ticket.created_at:
            res_t = (tracker.resolution_due_at - ticket.created_at).total_seconds() / 60
            resolution_times.append(res_t)
    
    return SLAComplianceResponse(
        total_tickets=total,
        sla_met=sla_met,
        sla_breached=sla_breached,
        compliance_percentage=round((sla_met / total) * 100, 2) if total > 0 else 0.0,
        avg_response_time_minutes=round(sum(response_times) / len(response_times), 2) if response_times else 0.0,
        avg_resolution_time_minutes=round(sum(resolution_times) / len(resolution_times), 2) if resolution_times else 0.0,
        by_priority=by_priority
    )


@router.get("/breaches")
def get_sla_breaches(
    current_user: User = Depends(require_roles("admin", "support")),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50
):
    """Get list of SLA breaches."""
    query = db.query(SLATracker).join(Ticket).filter(
        or_(
            SLATracker.is_response_breached == True,
            SLATracker.is_resolution_breached == True
        )
    )
    
    if current_user.role == "support":
        # Support sees breaches for their team/assigned tickets
        from app.models.ticket_assignment import TicketAssignment
        from sqlalchemy import and_
        query = query.filter(
            or_(
                Ticket.assignments.any(and_(
                    TicketAssignment.support_user_id == current_user.id,
                    TicketAssignment.is_current == True
                )),
                Ticket.team_id == current_user.team_id
            )
        )
    
    trackers = query.order_by(SLATracker.resolution_breached_at.desc().nullslast()).offset(skip).limit(limit).all()
    
    result = []
    for tracker in trackers:
        ticket = db.query(Ticket).filter(Ticket.id == tracker.ticket_id).first()
        result.append({
            "ticket_id": tracker.ticket_id,
            "ticket_number": ticket.ticket_number if ticket else None,
            "ticket_title": ticket.title if ticket else None,
            "priority": ticket.priority.value if ticket and hasattr(ticket.priority, 'value') else str(ticket.priority) if ticket else None,
            "response_breached": tracker.is_response_breached,
            "response_breached_at": tracker.response_breached_at,
            "resolution_breached": tracker.is_resolution_breached,
            "resolution_breached_at": tracker.resolution_breached_at,
            "escalation_level": tracker.escalation_level,
            "last_escalated_at": tracker.last_escalated_at
        })
    
    return result
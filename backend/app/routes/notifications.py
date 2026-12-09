from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.database import get_db
from app.models.user import User
from app.models.notification import Notification, NotificationType, NotificationChannel
from app.schemas.notification import NotificationResponse, NotificationPreferencesUpdate, NotificationPreferencesResponse
from app.services.auth import get_current_user, require_roles, _create_audit_log

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"]
)


@router.get("", response_model=List[NotificationResponse])
def get_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    unread_only: bool = False,
    limit: int = 50,
    offset: int = 0
):
    """Get notifications for the current user."""
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    
    if unread_only:
        query = query.filter(Notification.is_read == False)
    
    notifications = query.order_by(desc(Notification.created_at)).offset(offset).limit(limit).all()
    
    result = []
    for n in notifications:
        actor = db.query(User).filter(User.id == n.actor_id).first()
        result.append(NotificationResponse(
            id=n.id,
            type=n.type.value if hasattr(n.type, 'value') else str(n.type),
            title=n.title,
            message=n.message,
            ticket_id=n.ticket_id,
            comment_id=n.comment_id,
            actor_id=n.actor_id,
            actor_name=actor.name if actor else None,
            is_read=n.is_read,
            read_at=n.read_at,
            channels=n.channels.value if hasattr(n.channels, 'value') else str(n.channels),
            email_sent=n.email_sent,
            email_sent_at=n.email_sent_at,
            created_at=n.created_at
        ))
    
    return result


@router.get("/unread-count")
def get_unread_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get count of unread notifications."""
    count = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).count()
    
    return {"unread_count": count}


@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark a notification as read."""
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()
    
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
    
    return {"message": "Notification marked as read."}


@router.patch("/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark all notifications as read."""
    notifications = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).all()
    
    now = datetime.now(timezone.utc)
    for n in notifications:
        n.is_read = True
        n.read_at = now
    
    db.commit()
    
    return {"message": f"Marked {len(notifications)} notifications as read."}


@router.delete("/{notification_id}")
def delete_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a notification."""
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()
    
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    
    db.delete(notification)
    db.commit()
    
    return {"message": "Notification deleted."}


@router.get("/preferences", response_model=NotificationPreferencesResponse)
def get_notification_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get notification preferences for current user."""
    # In a real implementation, these would be stored in a user_preferences table
    # For now, return defaults
    return NotificationPreferencesResponse(
        email_notifications=True,
        in_app_notifications=True,
        assignment_alerts=True,
        status_changes=True
    )


@router.patch("/preferences", response_model=NotificationPreferencesResponse)
def update_notification_preferences(
    prefs: NotificationPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update notification preferences for current user."""
    # In a real implementation, these would be stored in a user_preferences table
    # For now, just return the updated values
    return NotificationPreferencesResponse(
        email_notifications=prefs.email_notifications if prefs.email_notifications is not None else True,
        in_app_notifications=prefs.in_app_notifications if prefs.in_app_notifications is not None else True,
        assignment_alerts=prefs.assignment_alerts if prefs.assignment_alerts is not None else True,
        status_changes=prefs.status_changes if prefs.status_changes is not None else True
    )
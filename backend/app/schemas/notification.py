from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class NotificationResponse(BaseModel):
    id: int
    type: str
    title: str
    message: str
    ticket_id: Optional[int] = None
    comment_id: Optional[int] = None
    actor_id: Optional[int] = None
    actor_name: Optional[str] = None
    is_read: bool
    read_at: Optional[datetime] = None
    channels: str
    email_sent: bool
    email_sent_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class NotificationPreferencesUpdate(BaseModel):
    email_notifications: Optional[bool] = None
    in_app_notifications: Optional[bool] = None
    assignment_alerts: Optional[bool] = None
    status_changes: Optional[bool] = None


class NotificationPreferencesResponse(BaseModel):
    email_notifications: bool
    in_app_notifications: bool
    assignment_alerts: bool
    status_changes: bool
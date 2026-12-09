
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class TicketPriority(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class TicketStatus(str, enum.Enum):
    OPEN = "Open"
    ACKNOWLEDGED = "Acknowledged"
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In Progress"
    PENDING_USER = "Pending User"
    PENDING_VENDOR = "Pending Vendor"
    ESCALATED = "Escalated"
    RESOLVED = "Resolved"
    CLOSED = "Closed"
    REOPENED = "Reopened"


class TicketImpact(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TicketUrgency(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ticket_number = Column(String(30), unique=True, nullable=False, index=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(50), nullable=False, index=True)
    priority = Column(SQLEnum(TicketPriority), nullable=False, default=TicketPriority.MEDIUM, index=True)
    impact = Column(SQLEnum(TicketImpact), nullable=True)
    urgency = Column(SQLEnum(TicketUrgency), nullable=True)
    status = Column(SQLEnum(TicketStatus), nullable=False, default=TicketStatus.OPEN, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True, index=True)
    tags = Column(Text, nullable=True)
    due_date = Column(DateTime, nullable=True)
    sla_deadline = Column(DateTime, nullable=True)
    resolution_date = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    creator = relationship(
        "User",
        back_populates="created_tickets",
        foreign_keys=[created_by]
    )

    department = relationship("Department", back_populates="tickets")
    team = relationship("Team", back_populates="tickets")

    assignments = relationship(
        "TicketAssignment",
        back_populates="ticket",
        order_by="TicketAssignment.assigned_at.desc()"
    )

    history = relationship(
        "TicketHistory",
        back_populates="ticket",
        order_by="TicketHistory.created_at.desc()"
    )

    comments = relationship("Comment", back_populates="ticket", order_by="Comment.created_at.asc()")
    attachments = relationship("Attachment", back_populates="ticket")
    sla_tracker = relationship("SLATracker", back_populates="ticket", uselist=False)

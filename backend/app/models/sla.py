from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SQLEnum, Boolean, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class SLAPriority(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class SLAPolicy(Base):
    __tablename__ = "sla_policies"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    priority = Column(SQLEnum(SLAPriority), nullable=False, unique=True, index=True)
    response_time_minutes = Column(Integer, nullable=False)
    resolution_time_minutes = Column(Integer, nullable=False)
    business_hours_only = Column(Boolean, nullable=False, default=True)
    business_hours_start = Column(Integer, nullable=False, default=9)
    business_hours_end = Column(Integer, nullable=False, default=17)
    business_days = Column(String(20), nullable=False, default="1,2,3,4,5")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    trackers = relationship("SLATracker", back_populates="policy")


class SLATracker(Base):
    __tablename__ = "sla_trackers"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False, unique=True, index=True)
    policy_id = Column(Integer, ForeignKey("sla_policies.id"), nullable=True, index=True)
    response_due_at = Column(DateTime, nullable=True)
    resolution_due_at = Column(DateTime, nullable=True)
    first_response_at = Column(DateTime, nullable=True)
    is_response_breached = Column(Boolean, nullable=False, default=False)
    is_resolution_breached = Column(Boolean, nullable=False, default=False)
    response_breached_at = Column(DateTime, nullable=True)
    resolution_breached_at = Column(DateTime, nullable=True)
    escalation_level = Column(Integer, nullable=False, default=0)
    last_escalated_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    ticket = relationship("Ticket", back_populates="sla_tracker")
    policy = relationship("SLAPolicy", back_populates="trackers")
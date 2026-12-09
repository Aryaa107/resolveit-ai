
from sqlalchemy import Column, Integer, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class TicketAssignment(Base):
    __tablename__ = "ticket_assignments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False, index=True)
    support_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    assigned_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_at = Column(DateTime, server_default=func.now())
    is_current = Column(Boolean, nullable=False, default=True, index=True)
    reassigned_from_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    note = Column(Text, nullable=True)

    ticket = relationship(
        "Ticket",
        back_populates="assignments"
    )

    support_user = relationship(
        "User",
        back_populates="support_assignments",
        foreign_keys=[support_user_id]
    )

    assigned_by_user = relationship(
        "User",
        back_populates="made_assignments",
        foreign_keys=[assigned_by]
    )

    reassigned_from = relationship(
        "User",
        foreign_keys=[reassigned_from_id]
    )

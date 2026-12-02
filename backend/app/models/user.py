
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="employee")
    created_at = Column(DateTime, server_default=func.now())

    created_tickets = relationship(
        "Ticket",
        back_populates="creator"
    )

    support_assignments = relationship(
        "TicketAssignment",
        back_populates="support_user",
        foreign_keys="TicketAssignment.support_user_id"
    )

    made_assignments = relationship(
        "TicketAssignment",
        back_populates="assigned_by_user",
        foreign_keys="TicketAssignment.assigned_by"
    )

    ticket_history = relationship(
        "TicketHistory",
        back_populates="user"
    )

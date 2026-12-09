
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    users = relationship("User", back_populates="department")
    tickets = relationship("Ticket", back_populates="department")


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    department = relationship("Department", back_populates="teams")
    users = relationship("User", back_populates="team")
    tickets = relationship("Ticket", back_populates="team")


Department.teams = relationship("Team", back_populates="department", order_by="Team.name")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="employee", index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True, index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    department = relationship("Department", back_populates="users")
    team = relationship("Team", back_populates="users")

    created_tickets = relationship(
        "Ticket",
        back_populates="creator",
        foreign_keys="Ticket.created_by"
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

    comments = relationship("Comment", back_populates="author")
    notifications = relationship("Notification", back_populates="user", foreign_keys="Notification.user_id")
    audit_logs = relationship("AuditLog", back_populates="user")

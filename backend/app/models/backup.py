from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SQLEnum, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class BackupStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class Backup(Base):
    __tablename__ = "backups"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=False)
    status = Column(SQLEnum(BackupStatus), nullable=False, default=BackupStatus.IN_PROGRESS, index=True)
    storage_type = Column(String(20), nullable=False, default="local")  # local, s3
    local_path = Column(String(500), nullable=True)
    s3_key = Column(String(500), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    related_backup_id = Column(Integer, ForeignKey("backups.id"), nullable=True)
    error_message = Column(Text, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), index=True)

    creator = relationship("User", foreign_keys=[created_by])
    related_backup = relationship("Backup", foreign_keys=[related_backup_id], remote_side=[id])
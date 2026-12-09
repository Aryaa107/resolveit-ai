from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.backup import Backup, BackupStatus
from app.services.auth import get_current_user, require_roles, _create_audit_log
from app.config import settings
import os
import shutil
import boto3
from botocore.exceptions import ClientError

router = APIRouter(
    prefix="/backup",
    tags=["Backup & Recovery"]
)


def _get_s3_client():
    """Create S3 client if credentials are configured."""
    if not all([settings.S3_ENDPOINT_URL, settings.S3_ACCESS_KEY, settings.S3_SECRET_KEY, settings.S3_BUCKET]):
        return None
    
    return boto3.client(
        's3',
        endpoint_url=settings.S3_ENDPOINT_URL,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name=settings.S3_REGION
    )


def _create_local_backup() -> tuple[str, int]:
    """Create a local SQLite database backup."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"resolveit_backup_{timestamp}.db"
    
    os.makedirs(settings.BACKUP_DIR, exist_ok=True)
    backup_path = os.path.join(settings.BACKUP_DIR, backup_filename)
    
    # Copy SQLite database file
    db_path = "./resolveit_ai.db"
    if not os.path.exists(db_path):
        raise FileNotFoundError("Database file not found")
    
    shutil.copy2(db_path, backup_path)
    file_size = os.path.getsize(backup_path)
    
    return backup_path, file_size


def _upload_to_s3(local_path: str, backup_filename: str) -> bool:
    """Upload backup to S3-compatible storage."""
    s3 = _get_s3_client()
    if not s3:
        return False
    
    try:
        s3.upload_file(local_path, settings.S3_BUCKET, f"backups/{backup_filename}")
        return True
    except ClientError as e:
        print(f"S3 upload error: {e}")
        return False


@router.post("", status_code=status.HTTP_201_CREATED)
def create_backup(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Create a manual database backup."""
    backup_record = Backup(
        filename="",
        file_size=0,
        status=BackupStatus.IN_PROGRESS,
        storage_type="local",
        created_by=current_user.id
    )
    
    db.add(backup_record)
    db.commit()
    db.refresh(backup_record)
    
    try:
        # Create local backup
        backup_path, file_size = _create_local_backup()
        backup_filename = os.path.basename(backup_path)
        
        # Update record
        backup_record.filename = backup_filename
        backup_record.file_size = file_size
        backup_record.local_path = backup_path
        
        # Try S3 upload if configured
        s3_client = _get_s3_client()
        if s3_client:
            s3_success = _upload_to_s3(backup_path, backup_filename)
            if s3_success:
                backup_record.storage_type = "s3"
                backup_record.s3_key = f"backups/{backup_filename}"
        
        backup_record.status = BackupStatus.COMPLETED
        backup_record.completed_at = datetime.now(timezone.utc)
        db.commit()
        
        _create_audit_log(
            db, current_user.id, "backup_create",
            resource_type="backup", resource_id=backup_record.id,
            new_values=f"filename={backup_filename}, size={file_size}"
        )
        
        return {
            "message": "Backup created successfully.",
            "backup_id": backup_record.id,
            "filename": backup_filename,
            "size": file_size
        }
        
    except Exception as e:
        backup_record.status = BackupStatus.FAILED
        backup_record.error_message = str(e)
        db.commit()
        
        _create_audit_log(
            db, current_user.id, "backup_create",
            resource_type="backup", resource_id=backup_record.id,
            success=False, error_message=str(e)
        )
        
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Backup failed: {str(e)}")


@router.get("")
def list_backups(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50
):
    """List all backups."""
    backups = db.query(Backup).order_by(Backup.created_at.desc()).offset(skip).limit(limit).all()
    
    result = []
    for b in backups:
        creator = db.query(User).filter(User.id == b.created_by).first()
        result.append({
            "id": b.id,
            "filename": b.filename,
            "file_size": b.file_size,
            "status": b.status.value if hasattr(b.status, 'value') else str(b.status),
            "storage_type": b.storage_type,
            "s3_key": b.s3_key,
            "created_by": b.created_by,
            "creator_name": creator.name if creator else None,
            "created_at": b.created_at,
            "completed_at": b.completed_at,
            "error_message": b.error_message
        })
    
    return result


@router.get("/{backup_id}/download")
def download_backup(
    backup_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Download a backup file."""
    from fastapi.responses import FileResponse
    
    backup = db.query(Backup).filter(Backup.id == backup_id).first()
    if not backup:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup not found.")
    
    if backup.status != BackupStatus.COMPLETED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Backup is not completed.")
    
    # If stored in S3, download from S3 first
    if backup.storage_type == "s3" and backup.s3_key:
        s3 = _get_s3_client()
        if s3:
            local_temp = os.path.join(settings.BACKUP_DIR, f"temp_{backup.filename}")
            try:
                s3.download_file(settings.S3_BUCKET, backup.s3_key, local_temp)
                backup.local_path = local_temp
            except ClientError as e:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to download from S3: {str(e)}")
    
    if not backup.local_path or not os.path.exists(backup.local_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup file not found locally.")
    
    return FileResponse(
        path=backup.local_path,
        filename=backup.filename,
        media_type="application/octet-stream"
    )


@router.post("/{backup_id}/restore")
def restore_backup(
    backup_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Restore database from backup (admin only)."""
    backup = db.query(Backup).filter(Backup.id == backup_id).first()
    if not backup:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup not found.")
    
    if backup.status != BackupStatus.COMPLETED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Backup is not completed.")
    
    # Download from S3 if needed
    if backup.storage_type == "s3" and backup.s3_key:
        s3 = _get_s3_client()
        if s3:
            local_temp = os.path.join(settings.BACKUP_DIR, f"restore_{backup.filename}")
            try:
                s3.download_file(settings.S3_BUCKET, backup.s3_key, local_temp)
                backup.local_path = local_temp
            except ClientError as e:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to download from S3: {str(e)}")
    
    if not backup.local_path or not os.path.exists(backup.local_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup file not found locally.")
    
    # Create a restore record
    restore_record = Backup(
        filename=f"restore_{backup.filename}",
        file_size=backup.file_size,
        status=BackupStatus.IN_PROGRESS,
        storage_type="restore",
        created_by=current_user.id,
        related_backup_id=backup_id
    )
    db.add(restore_record)
    db.commit()
    db.refresh(restore_record)
    
    try:
        # Create current database backup before restore
        current_backup_path, _ = _create_local_backup()
        
        # Restore the database
        db_path = "./resolveit_ai.db"
        shutil.copy2(backup.local_path, db_path)
        
        restore_record.status = BackupStatus.COMPLETED
        restore_record.completed_at = datetime.now(timezone.utc)
        db.commit()
        
        _create_audit_log(
            db, current_user.id, "backup_restore",
            resource_type="backup", resource_id=backup_id,
            new_values=f"restored_from={backup.filename}"
        )
        
        return {
            "message": "Database restored successfully. Please restart the application.",
            "restore_id": restore_record.id
        }
        
    except Exception as e:
        restore_record.status = BackupStatus.FAILED
        restore_record.error_message = str(e)
        db.commit()
        
        _create_audit_log(
            db, current_user.id, "backup_restore",
            resource_type="backup", resource_id=backup_id,
            success=False, error_message=str(e)
        )
        
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Restore failed: {str(e)}")


@router.delete("/{backup_id}")
def delete_backup(
    backup_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Delete a backup."""
    backup = db.query(Backup).filter(Backup.id == backup_id).first()
    if not backup:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup not found.")
    
    # Delete local file
    if backup.local_path and os.path.exists(backup.local_path):
        os.remove(backup.local_path)
    
    # Delete from S3
    if backup.storage_type == "s3" and backup.s3_key:
        s3 = _get_s3_client()
        if s3:
            try:
                s3.delete_object(Bucket=settings.S3_BUCKET, Key=backup.s3_key)
            except ClientError:
                pass  # Ignore S3 delete errors
    
    db.delete(backup)
    db.commit()
    
    _create_audit_log(
        db, current_user.id, "delete",
        resource_type="backup", resource_id=backup_id
    )
    
    return {"message": "Backup deleted successfully."}
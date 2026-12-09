import os
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.database import get_db
from app.models.user import User
from app.models.ticket import Ticket
from app.models.comment import Comment, Attachment, CommentVisibility
from app.models.ticket_history import TicketHistory
from app.models.ticket_assignment import TicketAssignment
from app.models.notification import AuditLog, AuditAction, Notification, NotificationType, NotificationChannel
from app.schemas.comment import CommentCreate, CommentUpdate, CommentResponse, AttachmentResponse
from app.services.auth import get_current_user, require_roles, _create_audit_log
from app.config import settings

router = APIRouter(
    prefix="/tickets",
    tags=["Comments & Attachments"]
)

# Allowed file types and max size (10MB)
ALLOWED_EXTENSIONS = {
    '.txt', '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp',
    '.zip', '.rar', '.7z', '.tar', '.gz',
    '.log', '.csv', '.json', '.xml',
    '.mp4', '.mov', '.avi', '.mkv'
}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Local upload directory
UPLOAD_DIR = "./uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _validate_file(filename: str, file_size: int) -> tuple[bool, str]:
    """Validate file extension and size."""
    ext = os.path.splitext(filename.lower())[1]
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"File type {ext} not allowed. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
    if file_size > MAX_FILE_SIZE:
        return False, f"File size exceeds maximum allowed size of {MAX_FILE_SIZE // (1024*1024)}MB"
    return True, ""


def _save_file(file: UploadFile) -> tuple[str, str]:
    """Save uploaded file and return (stored_filename, filepath)."""
    ext = os.path.splitext(file.filename)[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(UPLOAD_DIR, stored_name)
    
    with open(filepath, "wb") as f:
        content = file.file.read()
        f.write(content)
    
    return stored_name, filepath


@router.post("/{ticket_id}/comments", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
def add_comment(
    ticket_id: int,
    comment_data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a comment to a ticket."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    
    # Check permissions
    if current_user.role == "employee" and ticket.created_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to comment on this ticket.")
    
    # Support can only add internal notes if assigned or team member
    if current_user.role == "support":
        assignment = db.query(Ticket).filter(
            Ticket.id == ticket_id,
            Ticket.assignments.any(
                and_(
                    TicketAssignment.support_user_id == current_user.id,
                    TicketAssignment.is_current == True
                )
            )
        ).first()
        is_team_member = ticket.team_id == current_user.team_id
        if not assignment and not is_team_member and ticket.created_by != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to comment on this ticket.")
    
    # Employees cannot add internal notes
    if current_user.role == "employee" and comment_data.visibility == "internal":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Employees cannot add internal notes.")
    
    comment = Comment(
        ticket_id=ticket_id,
        author_id=current_user.id,
        content=comment_data.content.strip(),
        visibility=CommentVisibility(comment_data.visibility),
        is_system=False
    )
    
    db.add(comment)
    
    # Add to ticket history
    history_entry = TicketHistory(
        ticket_id=ticket_id,
        user_id=current_user.id,
        event_type="Comment Added",
        field_name="comment",
        old_value=None,
        new_value=comment_data.content[:100],
        note=f"{'Internal note' if comment_data.visibility == 'internal' else 'Comment'} added by {current_user.name}."
    )
    db.add(history_entry)
    
    # Create notifications for relevant users
    _create_comment_notifications(db, ticket, comment, current_user)
    
    db.commit()
    db.refresh(comment)
    
    _create_audit_log(
        db, current_user.id, AuditAction.CREATE,
        resource_type="comment", resource_id=comment.id,
        new_values=f"ticket_id={ticket_id}, visibility={comment_data.visibility}"
    )
    
    return CommentResponse(
        id=comment.id,
        ticket_id=comment.ticket_id,
        author_id=comment.author_id,
        author_name=current_user.name,
        content=comment.content,
        visibility=comment.visibility.value,
        is_system=comment.is_system,
        created_at=comment.created_at,
        updated_at=comment.updated_at
    )


def _create_comment_notifications(db: Session, ticket: Ticket, comment: Comment, author: User):
    """Create notifications for ticket stakeholders when a comment is added."""
    notify_users = set()
    
    # Notify ticket creator
    if ticket.created_by != author.id:
        notify_users.add(ticket.created_by)
    
    # Notify assigned support user
    assignment = db.query(Ticket).filter(
        Ticket.id == ticket.id
    ).first()
    if assignment:
        current_assignment = db.query(Ticket).filter(
            Ticket.id == ticket.id
        ).first()
        # Get current assignment from relationship
        from app.models.ticket_assignment import TicketAssignment
        current_assignment = db.query(TicketAssignment).filter(
            TicketAssignment.ticket_id == ticket.id,
            TicketAssignment.is_current == True
        ).first()
        if current_assignment and current_assignment.support_user_id != author.id:
            notify_users.add(current_assignment.support_user_id)
    
    # Notify team members if internal note
    if comment.visibility == CommentVisibility.INTERNAL and ticket.team_id:
        team_members = db.query(User).filter(
            User.team_id == ticket.team_id,
            User.role == "support",
            User.id != author.id
        ).all()
        for member in team_members:
            notify_users.add(member.id)
    
    # Create notifications
    for user_id in notify_users:
        if user_id == author.id:
            continue
        notification = Notification(
            user_id=user_id,
            type=NotificationType.COMMENT_ADDED,
            title=f"New {'internal note' if comment.visibility == CommentVisibility.INTERNAL else 'comment'} on ticket #{ticket.ticket_number}",
            message=f"{author.name} added a {'internal note' if comment.visibility == CommentVisibility.INTERNAL else 'comment'}: {comment.content[:100]}...",
            ticket_id=ticket.id,
            comment_id=comment.id,
            actor_id=author.id,
            channels=NotificationChannel.IN_APP
        )
        db.add(notification)


@router.get("/{ticket_id}/comments", response_model=list[CommentResponse])
def get_comments(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all comments for a ticket."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    
    # Check permissions
    if current_user.role == "employee" and ticket.created_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this ticket.")
    
    # Get comments - employees only see public comments
    query = db.query(Comment).filter(Comment.ticket_id == ticket_id)
    
    if current_user.role == "employee":
        query = query.filter(Comment.visibility == CommentVisibility.PUBLIC)
    
    comments = query.order_by(Comment.created_at.asc()).all()
    
    result = []
    for comment in comments:
        author = db.query(User).filter(User.id == comment.author_id).first()
        result.append(CommentResponse(
            id=comment.id,
            ticket_id=comment.ticket_id,
            author_id=comment.author_id,
            author_name=author.name if author else "Unknown",
            content=comment.content,
            visibility=comment.visibility.value,
            is_system=comment.is_system,
            created_at=comment.created_at,
            updated_at=comment.updated_at
        ))
    
    return result


@router.patch("/{ticket_id}/comments/{comment_id}", response_model=CommentResponse)
def update_comment(
    ticket_id: int,
    comment_id: int,
    comment_data: CommentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a comment."""
    comment = db.query(Comment).filter(
        Comment.id == comment_id,
        Comment.ticket_id == ticket_id
    ).first()
    
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found.")
    
    # Only author can edit their comment
    if comment.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to edit this comment.")
    
    # Employees cannot change visibility to internal
    if current_user.role == "employee" and comment_data.visibility == "internal":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Employees cannot add internal notes.")
    
    old_content = comment.content
    old_visibility = comment.visibility.value
    
    if comment_data.content is not None:
        comment.content = comment_data.content.strip()
    if comment_data.visibility is not None:
        comment.visibility = CommentVisibility(comment_data.visibility)
    
    comment.updated_at = datetime.utcnow()
    
    # Add to ticket history
    history_entry = TicketHistory(
        ticket_id=ticket_id,
        user_id=current_user.id,
        event_type="Comment Updated",
        field_name="comment",
        old_value=old_content[:100],
        new_value=comment.content[:100],
        note=f"Comment updated by {current_user.name}."
    )
    db.add(history_entry)
    
    db.commit()
    db.refresh(comment)
    
    author = db.query(User).filter(User.id == comment.author_id).first()
    return CommentResponse(
        id=comment.id,
        ticket_id=comment.ticket_id,
        author_id=comment.author_id,
        author_name=author.name if author else "Unknown",
        content=comment.content,
        visibility=comment.visibility.value,
        is_system=comment.is_system,
        created_at=comment.created_at,
        updated_at=comment.updated_at
    )


@router.delete("/{ticket_id}/comments/{comment_id}")
def delete_comment(
    ticket_id: int,
    comment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a comment."""
    comment = db.query(Comment).filter(
        Comment.id == comment_id,
        Comment.ticket_id == ticket_id
    ).first()
    
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found.")
    
    # Only author or admin can delete
    if comment.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this comment.")
    
    # Delete associated attachments first
    db.query(Attachment).filter(Attachment.comment_id == comment_id).delete()
    
    # Add to ticket history
    history_entry = TicketHistory(
        ticket_id=ticket_id,
        user_id=current_user.id,
        event_type="Comment Deleted",
        field_name="comment",
        old_value=comment.content[:100],
        new_value=None,
        note=f"Comment deleted by {current_user.name}."
    )
    db.add(history_entry)
    
    db.delete(comment)
    db.commit()
    
    _create_audit_log(
        db, current_user.id, AuditAction.DELETE,
        resource_type="comment", resource_id=comment_id
    )
    
    return {"message": "Comment deleted successfully."}


# Attachment endpoints
@router.post("/{ticket_id}/attachments", response_model=AttachmentResponse, status_code=status.HTTP_201_CREATED)
def upload_attachment(
    ticket_id: int,
    file: UploadFile = File(...),
    comment_id: int = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload an attachment to a ticket or comment."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    
    # Check permissions
    if current_user.role == "employee" and ticket.created_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to attach files to this ticket.")
    
    # Validate file
    file_size = 0
    content = file.file.read()
    file_size = len(content)
    file.file.seek(0)
    
    valid, error_msg = _validate_file(file.filename, file_size)
    if not valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_msg)
    
    # If comment_id provided, verify comment exists and user has access
    if comment_id:
        comment = db.query(Comment).filter(Comment.id == comment_id).first()
        if not comment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found.")
        if comment.visibility == CommentVisibility.INTERNAL and current_user.role == "employee":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to attach to internal comment.")
    
    # Save file
    stored_filename, filepath = _save_file(file)
    
    attachment = Attachment(
        ticket_id=ticket_id,
        comment_id=comment_id,
        filename=file.filename,
        stored_filename=stored_filename,
        content_type=file.content_type,
        file_size=file_size,
        uploaded_by=current_user.id
    )
    
    db.add(attachment)
    
    # Add to ticket history
    history_entry = TicketHistory(
        ticket_id=ticket_id,
        user_id=current_user.id,
        event_type="Attachment Added",
        field_name="attachment",
        old_value=None,
        new_value=file.filename,
        note=f"File '{file.filename}' uploaded by {current_user.name}."
    )
    db.add(history_entry)
    
    db.commit()
    db.refresh(attachment)
    
    _create_audit_log(
        db, current_user.id, AuditAction.CREATE,
        resource_type="attachment", resource_id=attachment.id,
        new_values=f"ticket_id={ticket_id}, filename={file.filename}, size={file_size}"
    )
    
    uploader = db.query(User).filter(User.id == attachment.uploaded_by).first()
    return AttachmentResponse(
        id=attachment.id,
        ticket_id=attachment.ticket_id,
        comment_id=attachment.comment_id,
        filename=attachment.filename,
        stored_filename=attachment.stored_filename,
        content_type=attachment.content_type,
        file_size=attachment.file_size,
        uploaded_by=attachment.uploaded_by,
        uploader_name=uploader.name if uploader else "Unknown",
        created_at=attachment.created_at
    )


@router.get("/{ticket_id}/attachments", response_model=list[AttachmentResponse])
def get_attachments(
    ticket_id: int,
    comment_id: int = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all attachments for a ticket or comment."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    
    # Check permissions
    if current_user.role == "employee" and ticket.created_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this ticket.")
    
    query = db.query(Attachment).filter(Attachment.ticket_id == ticket_id)
    
    if comment_id:
        query = query.filter(Attachment.comment_id == comment_id)
    
    # Employees cannot see attachments on internal comments
    if current_user.role == "employee":
        # Join with comments to filter internal
        from sqlalchemy.orm import joinedload
        query = query.join(Comment, Attachment.comment_id == Comment.id, isouter=True).filter(
            (Comment.visibility == CommentVisibility.PUBLIC) | (Comment.id.is_(None))
        )
    
    attachments = query.order_by(Attachment.created_at.desc()).all()
    
    result = []
    for attachment in attachments:
        uploader = db.query(User).filter(User.id == attachment.uploaded_by).first()
        result.append(AttachmentResponse(
            id=attachment.id,
            ticket_id=attachment.ticket_id,
            comment_id=attachment.comment_id,
            filename=attachment.filename,
            stored_filename=attachment.stored_filename,
            content_type=attachment.content_type,
            file_size=attachment.file_size,
            uploaded_by=attachment.uploaded_by,
            uploader_name=uploader.name if uploader else "Unknown",
            created_at=attachment.created_at
        ))
    
    return result


@router.get("/{ticket_id}/attachments/{attachment_id}/download")
def download_attachment(
    ticket_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Download an attachment."""
    from fastapi.responses import FileResponse
    
    attachment = db.query(Attachment).filter(
        Attachment.id == attachment_id,
        Attachment.ticket_id == ticket_id
    ).first()
    
    if not attachment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found.")
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    
    # Check permissions
    if current_user.role == "employee" and ticket.created_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to download this attachment.")
    
    # Check if attachment is on internal comment
    if attachment.comment_id and current_user.role == "employee":
        comment = db.query(Comment).filter(Comment.id == attachment.comment_id).first()
        if comment and comment.visibility == CommentVisibility.INTERNAL:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to download this attachment.")
    
    filepath = os.path.join(UPLOAD_DIR, attachment.stored_filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on disk.")
    
    return FileResponse(
        path=filepath,
        filename=attachment.filename,
        media_type=attachment.content_type or "application/octet-stream"
    )


@router.delete("/{ticket_id}/attachments/{attachment_id}")
def delete_attachment(
    ticket_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an attachment."""
    attachment = db.query(Attachment).filter(
        Attachment.id == attachment_id,
        Attachment.ticket_id == ticket_id
    ).first()
    
    if not attachment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found.")
    
    # Only uploader or admin can delete
    if attachment.uploaded_by != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this attachment.")
    
    # Delete file from disk
    filepath = os.path.join(UPLOAD_DIR, attachment.stored_filename)
    if os.path.exists(filepath):
        os.remove(filepath)
    
    # Add to ticket history
    history_entry = TicketHistory(
        ticket_id=ticket_id,
        user_id=current_user.id,
        event_type="Attachment Deleted",
        field_name="attachment",
        old_value=attachment.filename,
        new_value=None,
        note=f"File '{attachment.filename}' deleted by {current_user.name}."
    )
    db.add(history_entry)
    
    db.delete(attachment)
    db.commit()
    
    _create_audit_log(
        db, current_user.id, AuditAction.DELETE,
        resource_type="attachment", resource_id=attachment_id
    )
    
    return {"message": "Attachment deleted successfully."}
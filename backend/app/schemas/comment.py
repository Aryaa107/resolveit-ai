from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    content: str = Field(min_length=1)
    visibility: str = Field(default="public", pattern="^(public|internal)$")


class CommentUpdate(BaseModel):
    content: Optional[str] = Field(default=None, min_length=1)
    visibility: Optional[str] = Field(default=None, pattern="^(public|internal)$")


class CommentResponse(BaseModel):
    id: int
    ticket_id: int
    author_id: int
    author_name: str
    content: str
    visibility: str
    is_system: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AttachmentResponse(BaseModel):
    id: int
    ticket_id: int
    comment_id: Optional[int] = None
    filename: str
    stored_filename: str
    content_type: Optional[str] = None
    file_size: int
    uploaded_by: int
    uploader_name: str
    created_at: datetime

    class Config:
        from_attributes = True


class AttachmentUploadResponse(BaseModel):
    message: str
    attachment: AttachmentResponse
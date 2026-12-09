from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class KnowledgeCategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    display_order: int = 0


class KnowledgeCategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = None
    display_order: Optional[int] = None


class KnowledgeCategoryResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    display_order: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class KnowledgeArticleCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    summary: Optional[str] = None
    category_id: Optional[int] = None
    tags: Optional[str] = None
    status: str = Field(default="draft", pattern="^(draft|published|archived)$")


class KnowledgeArticleUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    content: Optional[str] = None
    summary: Optional[str] = None
    category_id: Optional[int] = None
    tags: Optional[str] = None
    status: Optional[str] = Field(default=None, pattern="^(draft|published|archived)$")


class KnowledgeArticleResponse(BaseModel):
    id: int
    title: str
    content: str
    summary: Optional[str] = None
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    tags: Optional[str] = None
    status: str
    view_count: int
    helpful_count: int
    not_helpful_count: int
    created_by: int
    created_by_name: Optional[str] = None
    updated_by: Optional[int] = None
    updated_by_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    published_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class KnowledgeArticleListResponse(BaseModel):
    id: int
    title: str
    summary: Optional[str] = None
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    tags: Optional[str] = None
    status: str
    view_count: int
    helpful_count: int
    not_helpful_count: int
    created_by_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class KnowledgeFeedbackCreate(BaseModel):
    is_helpful: bool
    comment: Optional[str] = None


class KnowledgeFeedbackResponse(BaseModel):
    id: int
    article_id: int
    user_id: int
    user_name: str
    is_helpful: bool
    comment: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class KnowledgeSearchResult(BaseModel):
    articles: List[KnowledgeArticleListResponse]
    total: int
    page: int
    page_size: int
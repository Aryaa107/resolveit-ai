from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, desc

from app.database import get_db
from app.models.user import User
from app.models.knowledge_document import (
    KnowledgeDocument,
    KnowledgeCategory,
    KnowledgeFeedback,
    KnowledgeTicketLink,
    ArticleStatus
)
from app.models.ticket import Ticket
from app.schemas.knowledge import (
    KnowledgeCategoryCreate,
    KnowledgeCategoryUpdate,
    KnowledgeCategoryResponse,
    KnowledgeArticleCreate,
    KnowledgeArticleUpdate,
    KnowledgeArticleResponse,
    KnowledgeArticleListResponse,
    KnowledgeFeedbackCreate,
    KnowledgeFeedbackResponse,
    KnowledgeSearchResult,
)
from app.services.auth import get_current_user, require_roles, _create_audit_log

router = APIRouter(
    prefix="/knowledge",
    tags=["Knowledge Base"]
)


# Category endpoints
@router.post("/categories", response_model=KnowledgeCategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    category_data: KnowledgeCategoryCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Create a new knowledge category."""
    existing = db.query(KnowledgeCategory).filter(KnowledgeCategory.name == category_data.name).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Category with this name already exists.")
    
    category = KnowledgeCategory(
        name=category_data.name,
        description=category_data.description,
        display_order=category_data.display_order
    )
    
    db.add(category)
    db.commit()
    db.refresh(category)
    
    _create_audit_log(
        db, current_user.id, "create",
        resource_type="knowledge_category", resource_id=category.id,
        new_values=f"name={category.name}"
    )
    
    return KnowledgeCategoryResponse.model_validate(category)


@router.get("/categories", response_model=List[KnowledgeCategoryResponse])
def list_categories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all knowledge categories."""
    categories = db.query(KnowledgeCategory).order_by(KnowledgeCategory.display_order, KnowledgeCategory.name).all()
    return [KnowledgeCategoryResponse.model_validate(c) for c in categories]


@router.get("/categories/{category_id}", response_model=KnowledgeCategoryResponse)
def get_category(
    category_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific knowledge category."""
    category = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    return KnowledgeCategoryResponse.model_validate(category)


@router.patch("/categories/{category_id}", response_model=KnowledgeCategoryResponse)
def update_category(
    category_id: int,
    category_data: KnowledgeCategoryUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Update a knowledge category."""
    category = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    
    old_values = f"name={category.name}, display_order={category.display_order}"
    
    if category_data.name is not None:
        existing = db.query(KnowledgeCategory).filter(
            KnowledgeCategory.name == category_data.name,
            KnowledgeCategory.id != category_id
        ).first()
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Category with this name already exists.")
        category.name = category_data.name
    if category_data.description is not None:
        category.description = category_data.description
    if category_data.display_order is not None:
        category.display_order = category_data.display_order
    
    category.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(category)
    
    new_values = f"name={category.name}, display_order={category.display_order}"
    _create_audit_log(
        db, current_user.id, "update",
        resource_type="knowledge_category", resource_id=category.id,
        old_values=old_values, new_values=new_values
    )
    
    return KnowledgeCategoryResponse.model_validate(category)


@router.delete("/categories/{category_id}")
def delete_category(
    category_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Delete a knowledge category."""
    category = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    
    # Check if category has articles
    article_count = db.query(KnowledgeDocument).filter(KnowledgeDocument.category_id == category_id).count()
    if article_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete category with {article_count} articles. Reassign or delete articles first."
        )
    
    db.delete(category)
    db.commit()
    
    _create_audit_log(
        db, current_user.id, "delete",
        resource_type="knowledge_category", resource_id=category_id
    )
    
    return {"message": "Category deleted successfully."}


# Article endpoints
@router.post("/articles", response_model=KnowledgeArticleResponse, status_code=status.HTTP_201_CREATED)
def create_article(
    article_data: KnowledgeArticleCreate,
    current_user: User = Depends(require_roles("admin", "support")),
    db: Session = Depends(get_db)
):
    """Create a new knowledge article."""
    if article_data.category_id:
        category = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == article_data.category_id).first()
        if not category:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    
    article = KnowledgeDocument(
        title=article_data.title,
        content=article_data.content,
        summary=article_data.summary,
        category_id=article_data.category_id,
        tags=article_data.tags,
        status=ArticleStatus(article_data.status),
        created_by=current_user.id,
        updated_by=current_user.id
    )
    
    if article.status == ArticleStatus.PUBLISHED:
        article.published_at = datetime.now(timezone.utc)
    
    db.add(article)
    db.commit()
    db.refresh(article)
    
    _create_audit_log(
        db, current_user.id, "create",
        resource_type="knowledge_article", resource_id=article.id,
        new_values=f"title={article.title}, status={article.status.value}"
    )
    
    return _build_article_response(db, article)


@router.get("/articles", response_model=KnowledgeSearchResult)
def search_articles(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    q: Optional[str] = Query(None, description="Search query"),
    category_id: Optional[int] = None,
    status: Optional[str] = Query(None, description="Filter by status"),
    tags: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100)
):
    """Search knowledge base articles."""
    query = db.query(KnowledgeDocument)
    
    # Employees can only see published articles
    if current_user.role == "employee":
        query = query.filter(KnowledgeDocument.status == ArticleStatus.PUBLISHED)
    
    if q:
        search_term = f"%{q}%"
        query = query.filter(
            or_(
                KnowledgeDocument.title.ilike(search_term),
                KnowledgeDocument.content.ilike(search_term),
                KnowledgeDocument.summary.ilike(search_term),
                KnowledgeDocument.tags.ilike(search_term)
            )
        )
    
    if category_id:
        query = query.filter(KnowledgeDocument.category_id == category_id)
    
    if status:
        query = query.filter(KnowledgeDocument.status == ArticleStatus(status))
    
    if tags:
        tag_terms = [t.strip() for t in tags.split(",")]
        for tag in tag_terms:
            query = query.filter(KnowledgeDocument.tags.ilike(f"%{tag}%"))
    
    total = query.count()
    articles = query.order_by(desc(KnowledgeDocument.updated_at)).offset((page - 1) * page_size).limit(page_size).all()
    
    results = [_build_article_list_response(db, a) for a in articles]
    
    return KnowledgeSearchResult(
        articles=results,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/articles/{article_id}", response_model=KnowledgeArticleResponse)
def get_article(
    article_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific knowledge article."""
    article = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    
    # Employees can only see published articles
    if current_user.role == "employee" and article.status != ArticleStatus.PUBLISHED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this article.")
    
    # Increment view count
    article.view_count += 1
    db.commit()
    
    return _build_article_response(db, article)


@router.patch("/articles/{article_id}", response_model=KnowledgeArticleResponse)
def update_article(
    article_id: int,
    article_data: KnowledgeArticleUpdate,
    current_user: User = Depends(require_roles("admin", "support")),
    db: Session = Depends(get_db)
):
    """Update a knowledge article."""
    article = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    
    old_status = article.status.value
    
    if article_data.title is not None:
        article.title = article_data.title
    if article_data.content is not None:
        article.content = article_data.content
    if article_data.summary is not None:
        article.summary = article_data.summary
    if article_data.category_id is not None:
        if article_data.category_id:
            category = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == article_data.category_id).first()
            if not category:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
        article.category_id = article_data.category_id
    if article_data.tags is not None:
        article.tags = article_data.tags
    if article_data.status is not None:
        new_status = ArticleStatus(article_data.status)
        if article.status != new_status:
            article.status = new_status
            if new_status == ArticleStatus.PUBLISHED and not article.published_at:
                article.published_at = datetime.now(timezone.utc)
    
    article.updated_by = current_user.id
    article.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(article)
    
    _create_audit_log(
        db, current_user.id, "update",
        resource_type="knowledge_article", resource_id=article.id,
        old_values=f"status={old_status}", new_values=f"status={article.status.value}"
    )
    
    return _build_article_response(db, article)


@router.delete("/articles/{article_id}")
def delete_article(
    article_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """Delete a knowledge article."""
    article = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    
    # Delete related feedback and links
    db.query(KnowledgeFeedback).filter(KnowledgeFeedback.article_id == article_id).delete()
    db.query(KnowledgeTicketLink).filter(KnowledgeTicketLink.article_id == article_id).delete()
    
    db.delete(article)
    db.commit()
    
    _create_audit_log(
        db, current_user.id, "delete",
        resource_type="knowledge_article", resource_id=article_id
    )
    
    return {"message": "Article deleted successfully."}


@router.post("/articles/{article_id}/feedback", response_model=KnowledgeFeedbackResponse, status_code=status.HTTP_201_CREATED)
def add_feedback(
    article_id: int,
    feedback_data: KnowledgeFeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add helpful/not helpful feedback to an article."""
    article = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    
    if article.status != ArticleStatus.PUBLISHED and current_user.role == "employee":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to provide feedback on this article.")
    
    # Check if user already provided feedback
    existing = db.query(KnowledgeFeedback).filter(
        KnowledgeFeedback.article_id == article_id,
        KnowledgeFeedback.user_id == current_user.id
    ).first()
    
    if existing:
        # Update existing feedback
        old_helpful = existing.is_helpful
        existing.is_helpful = feedback_data.is_helpful
        existing.comment = feedback_data.comment
        
        # Update article counters
        if old_helpful != feedback_data.is_helpful:
            if old_helpful:
                article.helpful_count -= 1
                article.not_helpful_count += 1
            else:
                article.helpful_count += 1
                article.not_helpful_count -= 1
    else:
        # Create new feedback
        feedback = KnowledgeFeedback(
            article_id=article_id,
            user_id=current_user.id,
            is_helpful=feedback_data.is_helpful,
            comment=feedback_data.comment
        )
        db.add(feedback)
        
        # Update article counters
        if feedback_data.is_helpful:
            article.helpful_count += 1
        else:
            article.not_helpful_count += 1
    
    db.commit()
    db.refresh(article)
    
    # Return the feedback
    feedback = db.query(KnowledgeFeedback).filter(
        KnowledgeFeedback.article_id == article_id,
        KnowledgeFeedback.user_id == current_user.id
    ).first()
    
    return KnowledgeFeedbackResponse(
        id=feedback.id,
        article_id=feedback.article_id,
        user_id=feedback.user_id,
        user_name=current_user.name,
        is_helpful=feedback.is_helpful,
        comment=feedback.comment,
        created_at=feedback.created_at
    )


@router.get("/articles/{article_id}/feedback", response_model=List[KnowledgeFeedbackResponse])
def get_article_feedback(
    article_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all feedback for an article."""
    article = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    
    feedback_list = db.query(KnowledgeFeedback).filter(
        KnowledgeFeedback.article_id == article_id
    ).order_by(desc(KnowledgeFeedback.created_at)).all()
    
    results = []
    for f in feedback_list:
        user = db.query(User).filter(User.id == f.user_id).first()
        results.append(KnowledgeFeedbackResponse(
            id=f.id,
            article_id=f.article_id,
            user_id=f.user_id,
            user_name=user.name if user else "Unknown",
            is_helpful=f.is_helpful,
            comment=f.comment,
            created_at=f.created_at
        ))
    
    return results


@router.post("/articles/{article_id}/link-ticket/{ticket_id}")
def link_article_to_ticket(
    article_id: int,
    ticket_id: int,
    current_user: User = Depends(require_roles("admin", "support")),
    db: Session = Depends(get_db)
):
    """Link a knowledge article to a ticket."""
    article = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    
    # Check if already linked
    existing = db.query(KnowledgeTicketLink).filter(
        KnowledgeTicketLink.article_id == article_id,
        KnowledgeTicketLink.ticket_id == ticket_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Article already linked to this ticket.")
    
    link = KnowledgeTicketLink(
        article_id=article_id,
        ticket_id=ticket_id,
        linked_by=current_user.id
    )
    
    db.add(link)
    db.commit()
    
    _create_audit_log(
        db, current_user.id, "create",
        resource_type="knowledge_ticket_link", resource_id=link.id,
        new_values=f"article_id={article_id}, ticket_id={ticket_id}"
    )
    
    return {"message": "Article linked to ticket successfully."}


@router.get("/articles/{article_id}/linked-tickets")
def get_linked_tickets(
    article_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all tickets linked to an article."""
    article = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    
    links = db.query(KnowledgeTicketLink).filter(
        KnowledgeTicketLink.article_id == article_id
    ).all()
    
    results = []
    for link in links:
        ticket = db.query(Ticket).filter(Ticket.id == link.ticket_id).first()
        linker = db.query(User).filter(User.id == link.linked_by).first()
        results.append({
            "ticket_id": ticket.id if ticket else None,
            "ticket_number": ticket.ticket_number if ticket else None,
            "ticket_title": ticket.title if ticket else None,
            "linked_by": linker.name if linker else "Unknown",
            "linked_at": link.created_at
        })
    
    return results


def _build_article_response(db: Session, article: KnowledgeDocument) -> KnowledgeArticleResponse:
    """Build full article response with related data."""
    creator = db.query(User).filter(User.id == article.created_by).first()
    updater = db.query(User).filter(User.id == article.updated_by).first() if article.updated_by else None
    category = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == article.category_id).first()
    
    feedback_list = db.query(KnowledgeFeedback).filter(
        KnowledgeFeedback.article_id == article.id
    ).all()
    
    linked_tickets = db.query(KnowledgeTicketLink).filter(
        KnowledgeTicketLink.article_id == article.id
    ).all()
    linked_ticket_ids = [link.ticket_id for link in linked_tickets]
    
    return KnowledgeArticleResponse(
        id=article.id,
        title=article.title,
        content=article.content,
        summary=article.summary,
        category_id=article.category_id,
        category_name=category.name if category else None,
        tags=article.tags,
        status=article.status.value if hasattr(article.status, 'value') else str(article.status),
        view_count=article.view_count,
        helpful_count=article.helpful_count,
        not_helpful_count=article.not_helpful_count,
        created_by=article.created_by,
        created_by_name=creator.name if creator else None,
        updated_by=article.updated_by,
        updated_by_name=updater.name if updater else None,
        created_at=article.created_at,
        updated_at=article.updated_at or article.created_at,
        published_at=article.published_at
    )


def _build_article_list_response(db: Session, article: KnowledgeDocument) -> KnowledgeArticleListResponse:
    """Build list article response."""
    creator = db.query(User).filter(User.id == article.created_by).first()
    category = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == article.category_id).first()
    
    return KnowledgeArticleListResponse(
        id=article.id,
        title=article.title,
        summary=article.summary,
        category_id=article.category_id,
        category_name=category.name if category else None,
        tags=article.tags,
        status=article.status.value if hasattr(article.status, 'value') else str(article.status),
        view_count=article.view_count,
        helpful_count=article.helpful_count,
        not_helpful_count=article.not_helpful_count,
        created_by_name=creator.name if creator else None,
        created_at=article.created_at,
        updated_at=article.updated_at or article.created_at
    )
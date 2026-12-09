from app.schemas.ticket import (
    TicketCreate,
    TicketResponse,
    TicketUpdate
)
from app.schemas.comment import (
    CommentCreate,
    CommentUpdate,
    CommentResponse,
    AttachmentResponse
)
from app.schemas.sla import (
    SLAPolicyCreate,
    SLAPolicyUpdate,
    SLAPolicyResponse,
    SLATrackerResponse,
    SLAComplianceResponse
)
from app.schemas.notification import (
    NotificationResponse,
    NotificationPreferencesUpdate,
    NotificationPreferencesResponse
)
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
    KnowledgeSearchResult
)
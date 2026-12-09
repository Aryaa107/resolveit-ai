
from typing import List, Optional
from pydantic import BaseModel, Field


class IncidentDescription(BaseModel):
    description: str = Field(min_length=5)


class ClassificationResponse(BaseModel):
    category: str
    suggested_priority: str


class SolutionResponse(BaseModel):
    suggestions: List[str]


class SimilarTicket(BaseModel):
    ticket_id: int
    ticket_number: str
    title: str
    category: str
    priority: str
    status: str
    similarity_score: float
    resolution_notes: Optional[str] = None


class RelevantArticle(BaseModel):
    article_id: int
    title: str
    summary: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[str] = None
    helpful_count: int
    view_count: int
    relevance_score: float


class AIInsightsResponse(BaseModel):
    classification: ClassificationResponse
    solutions: SolutionResponse
    similar_tickets: List[SimilarTicket] = []
    relevant_articles: List[RelevantArticle] = []
    duplicate_warning: bool = False
    potential_duplicates: List[SimilarTicket] = []

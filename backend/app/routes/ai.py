
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.ai import (
    IncidentDescription,
    ClassificationResponse,
    SolutionResponse,
    AIInsightsResponse
)

from app.services.ai import (
    classify_incident,
    suggest_solutions,
    get_ai_insights
)

router = APIRouter(
    prefix="/ai",
    tags=["AI Incident Assistant"]
)


@router.post(
    "/classify",
    response_model=ClassificationResponse
)
def classify_endpoint(data: IncidentDescription):
    return classify_incident(data.description)


@router.post(
    "/suggest-solution",
    response_model=SolutionResponse
)
def suggest_solution_endpoint(data: IncidentDescription):
    return suggest_solutions(data.description)


@router.post(
    "/insights",
    response_model=AIInsightsResponse
)
def get_ai_insights_endpoint(
    data: IncidentDescription,
    ticket_id: int = None,
    db: Session = Depends(get_db)
):
    return get_ai_insights(db, data.description, ticket_id)

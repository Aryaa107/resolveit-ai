
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models
from app.routes import auth, tickets, assignments, ai, analytics
from app.config import settings

app = FastAPI(
    title="ResolveIT AI",
    description="AI-Powered IT Service Desk and Incident Management System",
    version="1.0.0"
)

# Allow communication with the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
# College Edition: expose only the approved API operations

ALLOWED_ROUTES = {
    "auth": {
        ("/auth/register", "POST"),
        ("/auth/login", "POST"),
        ("/auth/me", "GET"),
        ("/auth/me", "PATCH"),
        ("/auth/change-password", "POST"),
    },
    "tickets": {
        ("/tickets", "POST"),
        ("/tickets", "GET"),
        ("/tickets/agents", "GET"),
        ("/tickets/activity", "GET"),
        ("/tickets/{ticket_id}", "GET"),
        ("/tickets/{ticket_id}", "PATCH"),
    },
    "assignments": {
        ("/tickets/{ticket_id}/assign", "POST"),
    },
    "ai": {
        ("/ai/classify", "POST"),
        ("/ai/suggest-solution", "POST"),
    },
    "analytics": {
        ("/analytics/summary", "GET"),
    },
}


def filter_router_routes(router, allowed_routes):
    router.routes[:] = [
        route
        for route in router.routes
        if any(
            route.path == path and method in (route.methods or set())
            for path, method in allowed_routes
        )
    ]


filter_router_routes(auth.router, ALLOWED_ROUTES["auth"])
filter_router_routes(tickets.router, ALLOWED_ROUTES["tickets"])
filter_router_routes(assignments.router, ALLOWED_ROUTES["assignments"])
filter_router_routes(ai.router, ALLOWED_ROUTES["ai"])
filter_router_routes(analytics.router, ALLOWED_ROUTES["analytics"])

app.include_router(auth.router, prefix="/api")
app.include_router(tickets.router, prefix="/api")
app.include_router(assignments.router, prefix="/api")
app.include_router(ai.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")



@app.get("/health")
def health_check():
    """Lightweight health probe used by the frontend connectivity banner."""
    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "version": app.version,
    }



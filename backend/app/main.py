
from fastapi import FastAPI

from app.database import engine, Base
from app import models
from app.routes import auth, tickets

app = FastAPI(
    title="ResolveIT AI",
    description="AI-Powered IT Service Desk and Incident Management System",
    version="1.0.0"
)

# Create database tables
Base.metadata.create_all(bind=engine)

# Register API routes
app.include_router(auth.router, prefix="/api")
app.include_router(tickets.router, prefix="/api")


@app.get("/")
def root():
    return {
        "message": "Welcome to ResolveIT AI API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "ResolveIT AI"
    }

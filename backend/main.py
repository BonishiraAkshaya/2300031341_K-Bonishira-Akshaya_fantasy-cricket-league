"""FastAPI application entrypoint for the AI-Powered Fantasy Cricket League System.

Phase 2 scope: the app boots, CORS is configured, Swagger UI (/docs) is
reachable, and /api/health reports database connectivity. Business routes
(auth, players, teams, AI, admin) are added in later phases.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database.health import check_database

app = FastAPI(
    title="AI-Powered Fantasy Cricket League System",
    description=(
        "Backend API for creating fantasy cricket teams, tracking player "
        "performance, calculating fantasy points, and generating AI-based "
        "player predictions and team recommendations."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Health"], summary="API root")
def root() -> dict:
    """Simple root endpoint used to confirm the API is running."""
    return {
        "message": "AI-Powered Fantasy Cricket League System API",
        "docs": "/docs",
        "status": "ok",
    }


@app.get("/api/health", tags=["Health"], summary="Health check")
def health() -> dict:
    """Application health plus database connectivity.

    The endpoint always returns 200 while the application itself is running;
    the ``database`` field reports connectivity separately so an unavailable
    database does not make the whole app look dead.
    """
    return {"status": "healthy", "database": check_database()}

"""FastAPI application entrypoint for the AI-Powered Fantasy Cricket League System.

Phase 7 scope: the layered architecture is
React -> FastAPI Routes -> Service Layer -> AI Service / DAO -> Supabase.
The backend covers authentication and fantasy business logic, ML-based
fantasy-point predictions and risk, an optimal rules-compliant team
recommendation (``/api/ai/...``) and a leaderboard, and is consumed by the
React frontend. A few thin read-only routes (``/api/config``,
``/api/points/leaderboard`` and ``/api/players/{id}/performance``) expose
existing configuration/service logic to that UI without duplicating logic.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from dao.exceptions import (
    ConstraintViolationError,
    DAOError,
    DatabaseConnectionError,
    DatabaseError,
    DuplicateRecordError,
    ForeignKeyViolationError,
    RecordNotFoundError,
)
from database.health import check_database
from exceptions import AppError
from routes import ai, auth, config, matches, players, points, teams, users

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

# --- DAO error -> HTTP status mapping ---------------------------------------
# The DAO layer raises storage-agnostic exceptions; turning them into HTTP
# responses is this (web) layer's responsibility. Keeping the mapping here
# means the routes stay thin and the DAO stays free of HTTP concerns.
_DAO_STATUS: dict[type[DAOError], int] = {
    RecordNotFoundError: 404,
    DuplicateRecordError: 409,
    ForeignKeyViolationError: 400,
    ConstraintViolationError: 400,
    DatabaseConnectionError: 503,
    DatabaseError: 500,
}


@app.exception_handler(DAOError)
async def dao_error_handler(request: Request, exc: DAOError) -> JSONResponse:
    """Convert any DAO exception into a meaningful JSON HTTP error."""
    status_code = _DAO_STATUS.get(type(exc), 500)
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """Convert a Service Layer business error into a meaningful JSON response."""
    return JSONResponse(
        status_code=exc.status_code, content={"detail": str(exc)}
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


# --- Routers ----------------------------------------------------------------
app.include_router(auth.router)
app.include_router(config.router)
app.include_router(users.router)
app.include_router(players.router)
app.include_router(matches.router)
app.include_router(teams.router)
app.include_router(points.router)
app.include_router(ai.router)

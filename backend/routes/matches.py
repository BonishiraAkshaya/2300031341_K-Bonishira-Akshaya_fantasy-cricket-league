"""Match routes (thin HTTP layer -> MatchService -> MatchDAO)."""

from typing import Any

from fastapi import APIRouter

from schemas.match import MatchCreate, MatchResponse
from services import MatchService

router = APIRouter(prefix="/api/matches", tags=["Matches"])

_matches = MatchService()


@router.get("", response_model=list[MatchResponse], summary="List / filter matches")
def list_matches(status: str | None = None) -> list[dict[str, Any]]:
    """Return matches, optionally filtered by status."""
    return _matches.list_matches(status=status)


@router.get("/{match_id}", response_model=MatchResponse, summary="Get a match")
def get_match(match_id: int) -> dict[str, Any]:
    """Return a single match by id, or 404 if it does not exist."""
    return _matches.get_match(match_id)


@router.post("", response_model=MatchResponse, status_code=201, summary="Create a match")
def create_match(payload: MatchCreate) -> dict[str, Any] | None:
    """Create a match."""
    return _matches.create_match(
        payload.team_a,
        payload.team_b,
        payload.match_date.isoformat(),
        payload.status,
        payload.venue,
    )

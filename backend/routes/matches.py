"""Match routes (thin HTTP layer).

Phase 3 scaffold: these endpoints call the DAO directly so the data-access
layer can be exercised. The Service Layer (Phase 4) will be inserted between
the routes and the DAOs.
"""

from fastapi import APIRouter

from dao.exceptions import RecordNotFoundError
from dao.match_dao import MatchDAO
from schemas.match import MatchCreate, MatchResponse

router = APIRouter(prefix="/api/matches", tags=["Matches"])

_match_dao = MatchDAO()


@router.get("", response_model=list[MatchResponse], summary="List / filter matches")
def list_matches(status: str | None = None) -> list[dict]:
    """Return matches, optionally filtered by status."""
    if status:
        return _match_dao.get_matches_by_status(status)
    return _match_dao.get_all_matches()


@router.get("/{match_id}", response_model=MatchResponse, summary="Get a match")
def get_match(match_id: int) -> dict:
    """Return a single match by id, or 404 if it does not exist."""
    match = _match_dao.get_match_by_id(match_id)
    if match is None:
        raise RecordNotFoundError(f"match {match_id} not found")
    return match


@router.post("", response_model=MatchResponse, status_code=201, summary="Create a match")
def create_match(payload: MatchCreate) -> dict:
    """Create a match (used to exercise the DAO write path)."""
    return _match_dao.create_match(
        payload.team_a,
        payload.team_b,
        payload.match_date.isoformat(),
        payload.status,
        payload.venue,
    )

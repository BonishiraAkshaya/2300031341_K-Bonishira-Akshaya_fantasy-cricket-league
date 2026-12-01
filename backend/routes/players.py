"""Player routes (thin HTTP layer -> PlayerService/PerformanceService -> DAO)."""

from typing import Any

from fastapi import APIRouter

from schemas.performance import PlayerPerformanceResponse
from schemas.player import PlayerCreate, PlayerResponse
from services import PerformanceService, PlayerService

router = APIRouter(prefix="/api/players", tags=["Players"])

_players = PlayerService()
_performance = PerformanceService()


@router.get("", response_model=list[PlayerResponse], summary="List / filter players")
def list_players(role: str | None = None, search: str | None = None) -> list[dict[str, Any]]:
    """Return players, optionally filtered by ``role`` or name ``search`` text."""
    return _players.list_players(role=role, search=search)


@router.get("/{player_id}", response_model=PlayerResponse, summary="Get a player")
def get_player(player_id: int) -> dict[str, Any]:
    """Return a single player by id, or 404 if it does not exist."""
    return _players.get_player(player_id)


@router.get(
    "/{player_id}/performance",
    response_model=list[PlayerPerformanceResponse],
    summary="List a player's match-by-match performance",
)
def list_player_performance(player_id: int) -> list[dict[str, Any]]:
    """Return the player's historical performance rows (recent form).

    Thin read-only wrapper over ``PerformanceService`` so the UI can show the
    real runs/wickets/catches/sixes/fantasy-points numbers instead of guessing.
    """
    # Confirm the player exists first so an unknown id is a clean 404.
    _players.get_player(player_id)
    return _performance.get_player_performance(player_id)


@router.post("", response_model=PlayerResponse, status_code=201, summary="Create a player")
def create_player(payload: PlayerCreate) -> dict[str, Any] | None:
    """Create a player (reference data)."""
    return _players.create_player(
        payload.name, payload.role, payload.price, payload.country
    )

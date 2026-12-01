"""Player routes (thin HTTP layer -> PlayerService -> PlayerDAO)."""

from typing import Any

from fastapi import APIRouter

from schemas.player import PlayerCreate, PlayerResponse
from services import PlayerService

router = APIRouter(prefix="/api/players", tags=["Players"])

_players = PlayerService()


@router.get("", response_model=list[PlayerResponse], summary="List / filter players")
def list_players(role: str | None = None, search: str | None = None) -> list[dict[str, Any]]:
    """Return players, optionally filtered by ``role`` or name ``search`` text."""
    return _players.list_players(role=role, search=search)


@router.get("/{player_id}", response_model=PlayerResponse, summary="Get a player")
def get_player(player_id: int) -> dict[str, Any]:
    """Return a single player by id, or 404 if it does not exist."""
    return _players.get_player(player_id)


@router.post("", response_model=PlayerResponse, status_code=201, summary="Create a player")
def create_player(payload: PlayerCreate) -> dict[str, Any] | None:
    """Create a player (reference data)."""
    return _players.create_player(
        payload.name, payload.role, payload.price, payload.country
    )

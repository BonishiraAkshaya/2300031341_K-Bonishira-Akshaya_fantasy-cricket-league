"""Player routes (thin HTTP layer).

Phase 3 scaffold: these endpoints call the DAO directly so the data-access
layer can be exercised. The Service Layer (Phase 4) will be inserted between
the routes and the DAOs.
"""

from fastapi import APIRouter

from dao.exceptions import RecordNotFoundError
from dao.player_dao import PlayerDAO
from schemas.player import PlayerCreate, PlayerResponse

router = APIRouter(prefix="/api/players", tags=["Players"])

_player_dao = PlayerDAO()


@router.get("", response_model=list[PlayerResponse], summary="List / filter players")
def list_players(role: str | None = None, search: str | None = None) -> list[dict]:
    """Return players, optionally filtered by ``role`` or name ``search`` text."""
    if role:
        return _player_dao.get_players_by_role(role)
    if search:
        return _player_dao.search_players(search)
    return _player_dao.get_all_players()


@router.get("/{player_id}", response_model=PlayerResponse, summary="Get a player")
def get_player(player_id: int) -> dict:
    """Return a single player by id, or 404 if it does not exist."""
    player = _player_dao.get_player_by_id(player_id)
    if player is None:
        raise RecordNotFoundError(f"player {player_id} not found")
    return player


@router.post("", response_model=PlayerResponse, status_code=201, summary="Create a player")
def create_player(payload: PlayerCreate) -> dict:
    """Create a player (used to exercise the DAO write path)."""
    return _player_dao.create_player(
        payload.name, payload.role, payload.price, payload.country
    )

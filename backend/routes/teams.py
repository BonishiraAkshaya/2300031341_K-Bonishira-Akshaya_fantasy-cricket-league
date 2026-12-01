"""Fantasy team routes (thin HTTP layer).

Phase 3 scaffold: these endpoints call the DAO directly so the data-access
layer can be exercised. Team-composition BUSINESS rules (11 players, budget,
roles, captain rules) are NOT enforced here -- they belong to the Service
Layer (Phase 4).
"""

from fastapi import APIRouter

from dao.exceptions import RecordNotFoundError
from dao.team_dao import TeamDAO
from schemas.team import (
    FantasyTeamCreate,
    FantasyTeamResponse,
    TeamPlayerCreate,
    TeamPlayerResponse,
)

router = APIRouter(prefix="/api/teams", tags=["Teams"])

_team_dao = TeamDAO()


@router.get("/{team_id}", response_model=FantasyTeamResponse, summary="Get a fantasy team")
def get_team(team_id: int) -> dict:
    """Return a single fantasy team by id, or 404 if it does not exist."""
    team = _team_dao.get_team_by_id(team_id)
    if team is None:
        raise RecordNotFoundError(f"team {team_id} not found")
    return team


@router.post("", response_model=FantasyTeamResponse, status_code=201, summary="Create a fantasy team")
def create_team(payload: FantasyTeamCreate) -> dict:
    """Create a fantasy team (composition rules are validated in Phase 4)."""
    return _team_dao.create_team(payload.user_id, payload.match_id, payload.team_name)


@router.get(
    "/{team_id}/players",
    response_model=list[TeamPlayerResponse],
    summary="List a team's players",
)
def list_team_players(team_id: int) -> list[dict]:
    """Return every selected player of a fantasy team."""
    return _team_dao.get_team_players(team_id)


@router.post(
    "/{team_id}/players",
    response_model=TeamPlayerResponse,
    status_code=201,
    summary="Add a player to a team",
)
def add_team_player(team_id: int, payload: TeamPlayerCreate) -> dict:
    """Add a player to a fantasy team (no business validation in Phase 3)."""
    return _team_dao.add_player_to_team(
        team_id,
        payload.player_id,
        payload.is_captain,
        payload.is_vice_captain,
    )


@router.delete(
    "/{team_id}/players/{player_id}",
    summary="Remove a player from a team",
)
def remove_team_player(team_id: int, player_id: int) -> dict:
    """Remove a player from a fantasy team, or 404 if the player is not in it."""
    removed = _team_dao.remove_player_from_team(team_id, player_id)
    if not removed:
        raise RecordNotFoundError(f"player {player_id} is not in team {team_id}")
    return {"removed": True}

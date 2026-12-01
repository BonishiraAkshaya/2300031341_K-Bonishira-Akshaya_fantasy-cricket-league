"""Fantasy team routes (thin HTTP layer -> TeamService -> DAO).

Every endpoint requires authentication. The owning user always comes from the
JWT (via ``get_current_user``), never from the request body, so a client cannot
act on another user's teams.
"""

from typing import Any

from fastapi import APIRouter, Depends

from auth import get_current_user
from schemas.team import (
    FantasyTeamResponse,
    SetPlayerRoleRequest,
    TeamCreateRequest,
    TeamDetailResponse,
    TeamPlayerCreate,
    TeamPlayerDetail,
    TeamPlayerResponse,
    TeamValidationResponse,
)
from services import TeamService

router = APIRouter(prefix="/api/teams", tags=["Teams"])

_teams = TeamService()


@router.post(
    "",
    response_model=FantasyTeamResponse,
    status_code=201,
    summary="Create a fantasy team",
)
def create_team(
    payload: TeamCreateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Create a fantasy team for the authenticated user for an open match."""
    return _teams.create_team(current_user["user_id"], payload.team_name, payload.match_id)


@router.get(
    "",
    response_model=list[FantasyTeamResponse],
    summary="List my fantasy teams",
)
def list_teams(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """Return only the authenticated user's fantasy teams."""
    return _teams.list_user_teams(current_user["user_id"])


@router.get(
    "/{team_id}",
    response_model=TeamDetailResponse,
    summary="Get one of my fantasy teams",
)
def get_team(
    team_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Return a team's players, captain, match and validation state."""
    return _teams.get_team_detail(team_id, current_user["user_id"])


@router.get(
    "/{team_id}/validate",
    response_model=TeamValidationResponse,
    summary="Validate a team's composition",
)
def validate_team(
    team_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Report whether the team satisfies the size/budget/role/captain rules."""
    return _teams.validate_team(team_id, current_user["user_id"])


@router.get(
    "/{team_id}/players",
    response_model=list[TeamPlayerDetail],
    summary="List a team's selected players",
)
def list_team_players(
    team_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """Return the players currently selected in a team."""
    return _teams.get_team_detail(team_id, current_user["user_id"])["players"]


@router.post(
    "/{team_id}/players",
    response_model=TeamPlayerResponse,
    status_code=201,
    summary="Add a player to a team",
)
def add_team_player(
    team_id: int,
    payload: TeamPlayerCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Add a player after enforcing size, duplicate, budget and role rules."""
    return _teams.add_player(team_id, payload.player_id, current_user["user_id"])


@router.delete(
    "/{team_id}/players/{player_id}",
    summary="Remove a player from a team",
)
def remove_team_player(
    team_id: int,
    player_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Remove a player from the team, or 404 if the player is not in it."""
    return _teams.remove_player(team_id, player_id, current_user["user_id"])


@router.put(
    "/{team_id}/captain",
    response_model=TeamDetailResponse,
    summary="Set the team captain",
)
def set_captain(
    team_id: int,
    payload: SetPlayerRoleRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Designate one of the selected players as the team's captain."""
    return _teams.set_captain(team_id, payload.player_id, current_user["user_id"])


@router.put(
    "/{team_id}/vice-captain",
    response_model=TeamDetailResponse,
    summary="Set the team vice-captain",
)
def set_vice_captain(
    team_id: int,
    payload: SetPlayerRoleRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Designate one of the selected players as the team's vice-captain."""
    return _teams.set_vice_captain(team_id, payload.player_id, current_user["user_id"])

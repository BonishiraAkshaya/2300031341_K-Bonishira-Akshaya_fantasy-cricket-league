"""Fantasy team and team-player request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from schemas.match import MatchResponse


class TeamCreateRequest(BaseModel):
    """Payload for creating a fantasy team.

    The owning user is taken from the authenticated JWT, never from the body,
    so a client cannot create a team on someone else's behalf.
    """

    team_name: str = Field(..., min_length=1, max_length=100)
    match_id: int


class FantasyTeamResponse(BaseModel):
    """Fantasy team data returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    team_id: int
    user_id: int
    match_id: int
    team_name: str
    created_at: datetime


class TeamPlayerCreate(BaseModel):
    """Payload for adding a player to a fantasy team.

    ``team_id`` comes from the URL path (nested route), so it is not part of
    the request body.
    """

    player_id: int


class TeamPlayerResponse(BaseModel):
    """Team-player join row returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    player_id: int
    is_captain: bool
    is_vice_captain: bool


class SetPlayerRoleRequest(BaseModel):
    """Payload for designating a team member as captain or vice-captain."""

    player_id: int


class TeamPlayerDetail(BaseModel):
    """A selected player, combining the join row with the player's details."""

    player_id: int
    name: str
    role: str
    price: float
    country: str
    is_captain: bool
    is_vice_captain: bool


class TeamValidationResponse(BaseModel):
    """Result of validating a fantasy team's composition."""

    valid: bool
    player_count: int
    budget_used: float
    budget_remaining: float
    captain: str | None = None
    vice_captain: str | None = None
    role_summary: dict[str, int]
    errors: list[str]


class TeamDetailResponse(BaseModel):
    """Full fantasy team view used by the frontend."""

    team_id: int
    user_id: int
    match_id: int
    team_name: str
    created_at: datetime
    players: list[TeamPlayerDetail]
    captain: str | None = None
    vice_captain: str | None = None
    match: MatchResponse | None = None
    validation: TeamValidationResponse

"""Fantasy team and team-player request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FantasyTeamCreate(BaseModel):
    """Payload for creating a fantasy team."""

    user_id: int
    match_id: int
    team_name: str = Field(..., min_length=1, max_length=100)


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
    is_captain: bool = False
    is_vice_captain: bool = False


class TeamPlayerResponse(BaseModel):
    """Team-player join row returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    player_id: int
    is_captain: bool
    is_vice_captain: bool

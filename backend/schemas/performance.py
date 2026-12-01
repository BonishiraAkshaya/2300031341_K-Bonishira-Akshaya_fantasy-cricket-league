"""Player performance request/response schemas."""

from pydantic import BaseModel, ConfigDict, Field


class PlayerPerformanceCreate(BaseModel):
    """Payload for creating a player performance record."""

    match_id: int
    player_id: int
    runs: int = Field(default=0, ge=0)
    wickets: int = Field(default=0, ge=0)
    catches: int = Field(default=0, ge=0)
    sixes: int = Field(default=0, ge=0)
    fantasy_points: float = Field(default=0, ge=0)


class PlayerPerformanceResponse(BaseModel):
    """Player performance data returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    match_id: int
    player_id: int
    runs: int
    wickets: int
    catches: int
    sixes: int
    fantasy_points: float

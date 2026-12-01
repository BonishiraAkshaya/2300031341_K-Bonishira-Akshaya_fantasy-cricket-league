"""Points request/response schemas."""

from pydantic import BaseModel, ConfigDict, Field


class PointsCreate(BaseModel):
    """Payload for creating a points record."""

    team_id: int
    match_id: int
    total_points: float = Field(default=0, ge=0)
    rank: int | None = Field(default=None, gt=0)


class PointsResponse(BaseModel):
    """Points data returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    match_id: int
    total_points: float
    rank: int | None = None

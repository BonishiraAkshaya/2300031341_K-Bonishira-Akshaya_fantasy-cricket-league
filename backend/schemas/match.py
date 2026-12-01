"""Match request/response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MatchStatus = Literal["UPCOMING", "COMPLETED", "CANCELLED"]


class MatchCreate(BaseModel):
    """Payload for creating a match."""

    team_a: str = Field(..., min_length=1, max_length=100)
    team_b: str = Field(..., min_length=1, max_length=100)
    match_date: datetime
    status: MatchStatus = "UPCOMING"
    venue: str | None = None


class MatchResponse(BaseModel):
    """Match data returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    match_id: int
    team_a: str
    team_b: str
    match_date: datetime
    status: str
    venue: str | None = None
    created_at: datetime

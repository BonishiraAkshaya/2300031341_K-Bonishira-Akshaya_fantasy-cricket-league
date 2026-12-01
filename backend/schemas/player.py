"""Player request/response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PlayerRole = Literal["Batsman", "Bowler", "All-Rounder", "Wicket-Keeper"]


class PlayerCreate(BaseModel):
    """Payload for creating a player."""

    name: str = Field(..., min_length=1, max_length=100)
    role: PlayerRole
    price: float = Field(..., gt=0)
    country: str = Field(..., min_length=1, max_length=100)


class PlayerUpdate(BaseModel):
    """Partial update payload for a player (all fields optional)."""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    role: PlayerRole | None = None
    price: float | None = Field(default=None, gt=0)
    country: str | None = Field(default=None, min_length=1, max_length=100)


class PlayerResponse(BaseModel):
    """Player data returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    player_id: int
    name: str
    role: str
    price: float
    country: str
    created_at: datetime

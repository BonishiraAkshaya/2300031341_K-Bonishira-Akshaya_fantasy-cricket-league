"""Prediction request/response schemas (AI enhancement)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

RiskLevel = Literal["LOW", "MEDIUM", "HIGH"]


class PredictionCreate(BaseModel):
    """Payload for storing a player prediction."""

    player_id: int
    match_id: int
    predicted_points: float = Field(..., ge=0)
    confidence: float = Field(..., ge=0, le=100)
    risk_level: RiskLevel
    model_version: str = Field(..., min_length=1, max_length=50)


class PredictionResponse(BaseModel):
    """Prediction data returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    prediction_id: int
    player_id: int
    match_id: int
    predicted_points: float
    confidence: float
    risk_level: str
    model_version: str
    created_at: datetime

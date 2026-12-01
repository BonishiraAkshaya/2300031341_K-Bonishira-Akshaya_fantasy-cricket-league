"""AI request/response schemas (Phase 5).

These describe the shape of the prediction and risk endpoints. Reusing
``RiskLevel`` from ``schemas.prediction`` keeps the allowed values in one place.
"""

from datetime import datetime

from pydantic import BaseModel, Field

from schemas.prediction import RiskLevel


class PredictionRequest(BaseModel):
    """Payload for ``POST /api/ai/predict-player``."""

    player_id: int = Field(..., gt=0, description="Player to predict for")
    match_id: int = Field(..., gt=0, description="Match the prediction is for")


class PlayerPredictionResponse(BaseModel):
    """A stored prediction together with its risk and form context."""

    prediction_id: int
    player_id: int
    match_id: int
    predicted_points: float
    confidence: float = Field(
        ...,
        ge=0,
        le=100,
        description=(
            "Model-quality / data-sufficiency indicator (higher = more "
            "trustworthy), not a statistical probability."
        ),
    )
    risk_level: RiskLevel
    risk_explanation: str
    model_version: str
    recent_average_points: float
    recent_points: list[float]
    consistency_score: float
    matches_played: int
    created_at: datetime


class PlayerRiskResponse(BaseModel):
    """A player's form and risk assessment (no prediction row required)."""

    player_id: int
    match_id: int | None = None
    risk_level: RiskLevel
    risk_explanation: str
    recent_average_points: float
    recent_points: list[float]
    consistency_score: float
    matches_played: int
    predicted_points: float | None = Field(
        default=None, description="Present only when the model is available."
    )
    model_version: str | None = None

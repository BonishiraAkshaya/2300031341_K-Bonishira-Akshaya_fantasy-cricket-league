"""AI routes (thin HTTP layer -> AIService -> AI module + DAOs).

Every endpoint requires authentication (the same JWT dependency used by the
Phase 4 team endpoints). No business logic or model code lives here -- the route
just validates the payload shape and forwards to ``AIService``.
"""

from typing import Any

from fastapi import APIRouter, Depends

from auth.dependencies import get_current_user
from schemas.ai import (
    PlayerPredictionResponse,
    PlayerRiskResponse,
    PredictionRequest,
    RecommendationRequest,
    TeamRecommendationResponse,
)
from services import AIService

router = APIRouter(
    prefix="/api/ai",
    tags=["AI"],
    dependencies=[Depends(get_current_user)],
)

_ai = AIService()


@router.post(
    "/predict-player",
    response_model=PlayerPredictionResponse,
    status_code=201,
    summary="Predict a player's fantasy points for a match",
)
def predict_player(payload: PredictionRequest) -> dict[str, Any]:
    """Generate, store and return a player's predicted fantasy points."""
    return _ai.predict_player(payload.player_id, payload.match_id)


@router.get(
    "/player/{player_id}/prediction/{match_id}",
    response_model=PlayerPredictionResponse,
    summary="Get a player's latest stored prediction",
)
def get_prediction(player_id: int, match_id: int) -> dict[str, Any]:
    """Return the most recent stored prediction for a player/match."""
    return _ai.get_player_prediction(player_id, match_id)


@router.get(
    "/player/{player_id}/risk",
    response_model=PlayerRiskResponse,
    summary="Get a player's form and risk level",
)
def get_risk(player_id: int, match_id: int | None = None) -> dict[str, Any]:
    """Return the player's form metrics and explainable risk level."""
    return _ai.get_player_risk(player_id, match_id)


@router.post(
    "/recommend-team",
    response_model=TeamRecommendationResponse,
    summary="Recommend an optimal fantasy team for a match",
)
def recommend_team(payload: RecommendationRequest) -> dict[str, Any]:
    """Return a validated fantasy-team recommendation (not saved automatically)."""
    return _ai.recommend_team(payload.match_id)

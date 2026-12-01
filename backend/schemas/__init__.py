"""Pydantic request/response schemas."""

from schemas.ai import (
    PlayerPredictionResponse,
    PlayerRiskResponse,
    PredictionRequest,
    RecommendationRequest,
    RecommendedPlayer,
    TeamRecommendationResponse,
)
from schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from schemas.match import MatchCreate, MatchResponse
from schemas.performance import PlayerPerformanceCreate, PlayerPerformanceResponse
from schemas.player import PlayerCreate, PlayerResponse, PlayerUpdate
from schemas.points import PointsCreate, PointsResponse
from schemas.prediction import PredictionCreate, PredictionResponse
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
from schemas.user import UserCreate, UserResponse

__all__ = [
    "UserCreate",
    "UserResponse",
    "RegisterRequest",
    "LoginRequest",
    "TokenResponse",
    "PlayerCreate",
    "PlayerUpdate",
    "PlayerResponse",
    "MatchCreate",
    "MatchResponse",
    "TeamCreateRequest",
    "FantasyTeamResponse",
    "TeamPlayerCreate",
    "TeamPlayerResponse",
    "SetPlayerRoleRequest",
    "TeamPlayerDetail",
    "TeamValidationResponse",
    "TeamDetailResponse",
    "PlayerPerformanceCreate",
    "PlayerPerformanceResponse",
    "PointsCreate",
    "PointsResponse",
    "PredictionCreate",
    "PredictionResponse",
    "PredictionRequest",
    "PlayerPredictionResponse",
    "PlayerRiskResponse",
    "RecommendationRequest",
    "RecommendedPlayer",
    "TeamRecommendationResponse",
]

"""Service Layer: business logic / orchestration.

Routes call services; services call DAOs. No route should talk to a DAO for
application business operations, and no service should contain raw
Supabase/PostgREST queries.
"""

from services.ai_service import AIService
from services.auth_service import AuthService
from services.match_service import MatchService
from services.performance_service import PerformanceService
from services.player_service import PlayerService
from services.points_service import PointsService
from services.team_service import TeamService
from services.user_service import UserService

__all__ = [
    "AIService",
    "AuthService",
    "UserService",
    "PlayerService",
    "MatchService",
    "TeamService",
    "PointsService",
    "PerformanceService",
]

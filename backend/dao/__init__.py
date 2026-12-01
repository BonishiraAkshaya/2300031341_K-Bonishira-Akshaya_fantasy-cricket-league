"""Data access layer (Supabase queries only).

Each DAO wraps one table (or one closely related pair of tables) and exposes
small, predictable read/write methods. Business rules never live here -- they
belong to the Service Layer (Phase 4).
"""

from dao.base import BaseDAO
from dao.exceptions import (
    ConstraintViolationError,
    DAOError,
    DatabaseConnectionError,
    DatabaseError,
    DuplicateRecordError,
    ForeignKeyViolationError,
    RecordNotFoundError,
)
from dao.match_dao import MatchDAO
from dao.performance_dao import PerformanceDAO
from dao.player_dao import PlayerDAO
from dao.points_dao import PointsDAO
from dao.prediction_dao import PredictionDAO
from dao.team_dao import TeamDAO
from dao.user_dao import UserDAO

__all__ = [
    "BaseDAO",
    "DAOError",
    "DatabaseConnectionError",
    "DatabaseError",
    "RecordNotFoundError",
    "DuplicateRecordError",
    "ForeignKeyViolationError",
    "ConstraintViolationError",
    "UserDAO",
    "PlayerDAO",
    "MatchDAO",
    "TeamDAO",
    "PerformanceDAO",
    "PointsDAO",
    "PredictionDAO",
]

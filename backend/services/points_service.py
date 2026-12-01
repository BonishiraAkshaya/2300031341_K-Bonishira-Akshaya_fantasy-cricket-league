"""Fantasy points and leaderboard business logic.

Scoring uses the values already defined in ``config.py`` (no second copy of the
constants) and reads player numbers from the ``player_performance`` table.
Captain and vice-captain multipliers are applied here, and totals are persisted
through ``PointsDAO``. Ranking (sorting + assigning ranks) is computed here, not
in the DAO.
"""

from __future__ import annotations

from typing import Any

from config import settings
from dao import PerformanceDAO, PointsDAO, TeamDAO, UserDAO


class PointsService:
    """Calculates fantasy points and builds leaderboards."""

    def __init__(
        self,
        team_dao: TeamDAO | None = None,
        performance_dao: PerformanceDAO | None = None,
        points_dao: PointsDAO | None = None,
        user_dao: UserDAO | None = None,
    ) -> None:
        self._teams = team_dao or TeamDAO()
        self._performance = performance_dao or PerformanceDAO()
        self._points = points_dao or PointsDAO()
        self._users = user_dao or UserDAO()

    # --- scoring -------------------------------------------------------------

    @staticmethod
    def calculate_player_points(performance: dict[str, Any] | None) -> float:
        """Calculate a player's base fantasy points from one performance row.

        Uses the project scoring configuration: runs, sixes, wickets and
        catches. (The schema stores no separate "fours" column, so
        ``POINTS_PER_FOUR`` has no matching data field and is not applied.)
        """
        if not performance:
            return 0.0
        points = (
            performance.get("runs", 0) * settings.POINTS_PER_RUN
            + performance.get("sixes", 0) * settings.POINTS_PER_SIX
            + performance.get("wickets", 0) * settings.POINTS_PER_WICKET
            + performance.get("catches", 0) * settings.POINTS_PER_CATCH
        )
        return float(points)

    def calculate_team_points(self, team_id: int, match_id: int) -> dict[str, Any]:
        """Calculate a team's total points for a match, with a per-player breakdown."""
        total = 0.0
        breakdown: list[dict[str, Any]] = []
        for link in self._teams.get_team_players(team_id):
            performance = self._performance.get_player_match_performance(
                link["player_id"], match_id
            )
            base = self.calculate_player_points(performance)
            if link.get("is_captain"):
                multiplier = settings.CAPTAIN_MULTIPLIER
            elif link.get("is_vice_captain"):
                multiplier = settings.VICE_CAPTAIN_MULTIPLIER
            else:
                multiplier = 1.0
            awarded = round(base * multiplier, 2)
            total = round(total + awarded, 2)
            breakdown.append(
                {
                    "player_id": link["player_id"],
                    "base_points": base,
                    "multiplier": multiplier,
                    "points": awarded,
                }
            )
        return {
            "team_id": team_id,
            "match_id": match_id,
            "total_points": total,
            "players": breakdown,
        }

    def store_team_points(self, team_id: int, match_id: int) -> dict[str, Any]:
        """Calculate and persist (create or update) a team's match points."""
        result = self.calculate_team_points(team_id, match_id)
        total = result["total_points"]
        existing = self._points.get_team_match_points(team_id, match_id)
        if existing is None:
            record = self._points.create_points(team_id, match_id, total)
        else:
            record = self._points.update_points(existing["id"], {"total_points": total})
        result["record"] = record
        return result

    # --- leaderboard ---------------------------------------------------------

    def get_leaderboard(self, match_id: int | None = None) -> list[dict[str, Any]]:
        """Return ranked leaderboard entries (highest points first).

        Ties share the same rank (standard competition ranking: 1, 2, 2, 4).
        """
        rows = self._points.get_leaderboard_data(match_id)
        entries: list[dict[str, Any]] = []
        previous_points: float | None = None
        previous_rank = 0

        for position, row in enumerate(rows, start=1):
            points = float(row["total_points"])
            if previous_points is not None and points == previous_points:
                rank = previous_rank
            else:
                rank = position
            previous_rank = rank
            previous_points = points

            team = self._teams.get_team_by_id(row["team_id"])
            user = self._users.get_user_by_id(team["user_id"]) if team else None
            entries.append(
                {
                    "rank": rank,
                    "points_id": row["id"],
                    "team_id": row["team_id"],
                    "team_name": team["team_name"] if team else None,
                    "user_id": team["user_id"] if team else None,
                    "user_name": user["name"] if user else None,
                    "match_id": row["match_id"],
                    "total_points": points,
                }
            )
        return entries

    def recalculate_match_ranks(self, match_id: int) -> list[dict[str, Any]]:
        """Assign and persist ranks for every team in a match, returning them."""
        entries = self.get_leaderboard(match_id)
        for entry in entries:
            self._points.update_points(entry["points_id"], {"rank": entry["rank"]})
        return entries

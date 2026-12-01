"""Player performance business logic.

This is a thin coordinator over ``PerformanceDAO``: it keeps the route layer
away from the DAO and gives later AI/ML services a single place to read
performance data from.
"""

from __future__ import annotations

from typing import Any

from dao import PerformanceDAO


class PerformanceService:
    """Coordinates player-performance reads/writes via ``PerformanceDAO``."""

    def __init__(self, performance_dao: PerformanceDAO | None = None) -> None:
        self._performance = performance_dao or PerformanceDAO()

    def get_player_performance(self, player_id: int) -> list[dict[str, Any]]:
        """Return every performance record for a player."""
        return self._performance.get_player_performance(player_id)

    def get_match_performance(self, match_id: int) -> list[dict[str, Any]]:
        """Return every performance record for a match."""
        return self._performance.get_match_performance(match_id)

    def get_player_match_performance(
        self, player_id: int, match_id: int
    ) -> dict[str, Any] | None:
        """Return a player's performance in one match, or ``None``."""
        return self._performance.get_player_match_performance(player_id, match_id)

    def create_performance(
        self,
        match_id: int,
        player_id: int,
        runs: int = 0,
        wickets: int = 0,
        catches: int = 0,
        sixes: int = 0,
        fantasy_points: float = 0,
    ) -> dict[str, Any] | None:
        """Create a performance record."""
        return self._performance.create_performance(
            match_id, player_id, runs, wickets, catches, sixes, fantasy_points
        )

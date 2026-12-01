"""Player performance data access (``player_performance`` table).

Only database operations live here. This data feeds the fantasy scoring and
the future AI/ML features, but neither is implemented in the DAO.
"""

from typing import Any

from dao.base import BaseDAO, handle_db_errors


class PerformanceDAO(BaseDAO):
    """CRUD and filtering operations for the ``player_performance`` table."""

    TABLE = "player_performance"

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
        """Insert a performance record and return it."""
        payload = {
            "match_id": match_id,
            "player_id": player_id,
            "runs": runs,
            "wickets": wickets,
            "catches": catches,
            "sixes": sixes,
            "fantasy_points": fantasy_points,
        }
        with handle_db_errors():
            response = self.client.table(self.TABLE).insert(payload).execute()
        return self._row(response)

    def get_performance_by_id(self, performance_id: int) -> dict[str, Any] | None:
        """Return a performance record by primary key, or ``None`` if missing."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("id", performance_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def get_player_performance(self, player_id: int) -> list[dict[str, Any]]:
        """Return every performance record for a player."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("player_id", player_id)
                .order("id")
                .execute()
            )
        return response.data or []

    def get_match_performance(self, match_id: int) -> list[dict[str, Any]]:
        """Return every performance record for a match."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("match_id", match_id)
                .order("id")
                .execute()
            )
        return response.data or []

    def get_player_match_performance(
        self, player_id: int, match_id: int
    ) -> dict[str, Any] | None:
        """Return a player's performance in a single match, or ``None``."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("player_id", player_id)
                .eq("match_id", match_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def update_performance(
        self, performance_id: int, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Apply ``updates`` to a performance record and return the row."""
        if not updates:
            return self.get_performance_by_id(performance_id)
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .update(updates)
                .eq("id", performance_id)
                .execute()
            )
        return self._row(response)

    def delete_performance(self, performance_id: int) -> bool:
        """Delete a performance record. Returns ``True`` if a row was removed."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .delete()
                .eq("id", performance_id)
                .execute()
            )
        return bool(response.data)

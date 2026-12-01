"""Match data access (``matches`` table).

Only database operations live here. Team-selection rules belong to later
phases and are NOT implemented in the DAO.
"""

from typing import Any

from dao.base import BaseDAO, handle_db_errors


class MatchDAO(BaseDAO):
    """CRUD and status-filtering operations for the ``matches`` table."""

    TABLE = "matches"

    def create_match(
        self,
        team_a: str,
        team_b: str,
        match_date: str,
        status: str = "UPCOMING",
        venue: str | None = None,
    ) -> dict[str, Any] | None:
        """Insert a new match and return it."""
        payload = {
            "team_a": team_a,
            "team_b": team_b,
            "match_date": match_date,
            "status": status,
            "venue": venue,
        }
        with handle_db_errors():
            response = self.client.table(self.TABLE).insert(payload).execute()
        return self._row(response)

    def get_match_by_id(self, match_id: int) -> dict[str, Any] | None:
        """Return a single match by primary key, or ``None`` if missing."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("match_id", match_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def get_all_matches(self) -> list[dict[str, Any]]:
        """Return every match ordered by date."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .order("match_date")
                .execute()
            )
        return response.data or []

    def get_matches_by_status(self, status: str) -> list[dict[str, Any]]:
        """Return all matches with the given status, ordered by date."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("status", status)
                .order("match_date")
                .execute()
            )
        return response.data or []

    def get_upcoming_matches(self) -> list[dict[str, Any]]:
        """Return matches with status ``UPCOMING``."""
        return self.get_matches_by_status("UPCOMING")

    def get_completed_matches(self) -> list[dict[str, Any]]:
        """Return matches with status ``COMPLETED``."""
        return self.get_matches_by_status("COMPLETED")

    def update_match(self, match_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Apply ``updates`` to a match and return the updated row."""
        if not updates:
            return self.get_match_by_id(match_id)
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .update(updates)
                .eq("match_id", match_id)
                .execute()
            )
        return self._row(response)

    def delete_match(self, match_id: int) -> bool:
        """Delete a match. Returns ``True`` if a row was removed."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .delete()
                .eq("match_id", match_id)
                .execute()
            )
        return bool(response.data)

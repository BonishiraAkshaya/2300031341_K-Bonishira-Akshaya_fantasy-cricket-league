"""Points data access (``points`` table).

Only stores/retrieves point records. The scoring business logic (how many
points a team earned) is NOT implemented here -- it belongs to the Service
Layer. ``get_leaderboard_data`` only sorts stored records; it does not compute
any ranking rules.
"""

from typing import Any

from dao.base import BaseDAO, handle_db_errors


class PointsDAO(BaseDAO):
    """CRUD and read operations for the ``points`` table."""

    TABLE = "points"

    def create_points(
        self,
        team_id: int,
        match_id: int,
        total_points: float = 0,
        rank: int | None = None,
    ) -> dict[str, Any] | None:
        """Insert a points record for a fantasy team in a match."""
        payload = {
            "team_id": team_id,
            "match_id": match_id,
            "total_points": total_points,
            "rank": rank,
        }
        with handle_db_errors():
            response = self.client.table(self.TABLE).insert(payload).execute()
        return self._row(response)

    def get_points_by_team(self, team_id: int) -> list[dict[str, Any]]:
        """Return every points record for a fantasy team."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("team_id", team_id)
                .order("id")
                .execute()
            )
        return response.data or []

    def get_points_by_match(self, match_id: int) -> list[dict[str, Any]]:
        """Return every points record for a match."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("match_id", match_id)
                .order("id")
                .execute()
            )
        return response.data or []

    def get_team_match_points(
        self, team_id: int, match_id: int
    ) -> dict[str, Any] | None:
        """Return the points record for a team/match, or ``None``."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("team_id", team_id)
                .eq("match_id", match_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def update_points(self, points_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Apply ``updates`` to a points record and return the updated row."""
        if not updates:
            return self.get_team_match_points_by_id(points_id)
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .update(updates)
                .eq("id", points_id)
                .execute()
            )
        return self._row(response)

    def get_team_match_points_by_id(self, points_id: int) -> dict[str, Any] | None:
        """Return a points record by primary key, or ``None`` if missing."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("id", points_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def delete_points(self, points_id: int) -> bool:
        """Delete a points record. Returns ``True`` if a row was removed."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .delete()
                .eq("id", points_id)
                .execute()
            )
        return bool(response.data)

    def get_leaderboard_data(self, match_id: int | None = None) -> list[dict[str, Any]]:
        """Return stored points sorted by total points (descending).

        This only retrieves and orders existing records. Computing ranks and
        deciding scoring rules is the Service Layer's responsibility.
        """
        with handle_db_errors():
            query = self.client.table(self.TABLE).select("*")
            if match_id is not None:
                query = query.eq("match_id", match_id)
            response = query.order("total_points", desc=True).execute()
        return response.data or []

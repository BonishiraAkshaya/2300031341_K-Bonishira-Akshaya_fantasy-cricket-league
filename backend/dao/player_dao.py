"""Player data access (``players`` table).

Only database operations live here. Fantasy-team rules (budget, role limits,
team size) are NOT implemented in the DAO -- they belong to the Service Layer.
"""

from typing import Any

from dao.base import BaseDAO, handle_db_errors


class PlayerDAO(BaseDAO):
    """CRUD and filtering operations for the ``players`` table."""

    TABLE = "players"

    def create_player(
        self,
        name: str,
        role: str,
        price: float,
        country: str,
    ) -> dict[str, Any] | None:
        """Insert a new player and return it."""
        payload = {"name": name, "role": role, "price": price, "country": country}
        with handle_db_errors():
            response = self.client.table(self.TABLE).insert(payload).execute()
        return self._row(response)

    def get_player_by_id(self, player_id: int) -> dict[str, Any] | None:
        """Return a single player by primary key, or ``None`` if missing."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("player_id", player_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def get_all_players(self) -> list[dict[str, Any]]:
        """Return every player ordered by id."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .order("player_id")
                .execute()
            )
        return response.data or []

    def get_players_by_role(self, role: str) -> list[dict[str, Any]]:
        """Return all players with the given role."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("role", role)
                .order("player_id")
                .execute()
            )
        return response.data or []

    def search_players(self, text: str) -> list[dict[str, Any]]:
        """Return players whose name contains ``text`` (case-insensitive)."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .ilike("name", f"%{text}%")
                .order("player_id")
                .execute()
            )
        return response.data or []

    def update_player(self, player_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Apply ``updates`` to a player and return the updated row."""
        if not updates:
            return self.get_player_by_id(player_id)
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .update(updates)
                .eq("player_id", player_id)
                .execute()
            )
        return self._row(response)

    def delete_player(self, player_id: int) -> bool:
        """Delete a player. Returns ``True`` if a row was removed."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .delete()
                .eq("player_id", player_id)
                .execute()
            )
        return bool(response.data)

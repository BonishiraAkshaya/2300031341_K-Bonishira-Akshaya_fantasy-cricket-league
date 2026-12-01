"""Fantasy team data access (``fantasy_teams`` + ``fantasy_team_players``).

Only database operations live here. The composition BUSINESS rules
(exactly 11 players, budget limit, role distribution, captain/vice-captain
validation) are NOT implemented in the DAO -- they belong to the Service Layer
(Phase 4). The DAO simply performs the requested database operation.
"""

from typing import Any

from dao.base import BaseDAO, handle_db_errors


class TeamDAO(BaseDAO):
    """CRUD operations for fantasy teams and their selected players."""

    TEAMS = "fantasy_teams"
    TEAM_PLAYERS = "fantasy_team_players"

    # --- Fantasy team operations -------------------------------------------------

    def create_team(
        self,
        user_id: int,
        match_id: int,
        team_name: str,
    ) -> dict[str, Any] | None:
        """Create a fantasy team for a user/match and return it."""
        payload = {"user_id": user_id, "match_id": match_id, "team_name": team_name}
        with handle_db_errors():
            response = self.client.table(self.TEAMS).insert(payload).execute()
        return self._row(response)

    def get_team_by_id(self, team_id: int) -> dict[str, Any] | None:
        """Return a fantasy team by primary key, or ``None`` if missing."""
        with handle_db_errors():
            response = (
                self.client.table(self.TEAMS)
                .select("*")
                .eq("team_id", team_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def get_teams_by_user(self, user_id: int) -> list[dict[str, Any]]:
        """Return all fantasy teams belonging to a user."""
        with handle_db_errors():
            response = (
                self.client.table(self.TEAMS)
                .select("*")
                .eq("user_id", user_id)
                .order("team_id")
                .execute()
            )
        return response.data or []

    def get_team_by_user_and_match(
        self, user_id: int, match_id: int
    ) -> dict[str, Any] | None:
        """Return a user's fantasy team for a specific match, or ``None``."""
        with handle_db_errors():
            response = (
                self.client.table(self.TEAMS)
                .select("*")
                .eq("user_id", user_id)
                .eq("match_id", match_id)
                .order("team_id")
                .limit(1)
                .execute()
            )
        return self._row(response)

    def update_team(self, team_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Apply ``updates`` to a fantasy team and return the updated row."""
        if not updates:
            return self.get_team_by_id(team_id)
        with handle_db_errors():
            response = (
                self.client.table(self.TEAMS)
                .update(updates)
                .eq("team_id", team_id)
                .execute()
            )
        return self._row(response)

    def delete_team(self, team_id: int) -> bool:
        """Delete a fantasy team (cascades to its players). Returns success."""
        with handle_db_errors():
            response = (
                self.client.table(self.TEAMS)
                .delete()
                .eq("team_id", team_id)
                .execute()
            )
        return bool(response.data)

    # --- Team-player operations --------------------------------------------------

    def add_player_to_team(
        self,
        team_id: int,
        player_id: int,
        is_captain: bool = False,
        is_vice_captain: bool = False,
    ) -> dict[str, Any] | None:
        """Add a player to a fantasy team and return the join row."""
        payload = {
            "team_id": team_id,
            "player_id": player_id,
            "is_captain": is_captain,
            "is_vice_captain": is_vice_captain,
        }
        with handle_db_errors():
            response = self.client.table(self.TEAM_PLAYERS).insert(payload).execute()
        return self._row(response)

    def remove_player_from_team(self, team_id: int, player_id: int) -> bool:
        """Remove a player from a fantasy team. Returns ``True`` if removed."""
        with handle_db_errors():
            response = (
                self.client.table(self.TEAM_PLAYERS)
                .delete()
                .eq("team_id", team_id)
                .eq("player_id", player_id)
                .execute()
            )
        return bool(response.data)

    def get_team_players(self, team_id: int) -> list[dict[str, Any]]:
        """Return every player row of a fantasy team."""
        with handle_db_errors():
            response = (
                self.client.table(self.TEAM_PLAYERS)
                .select("*")
                .eq("team_id", team_id)
                .order("id")
                .execute()
            )
        return response.data or []

    def get_team_player(self, team_id: int, player_id: int) -> dict[str, Any] | None:
        """Return one team-player join row, or ``None`` if the player is absent."""
        with handle_db_errors():
            response = (
                self.client.table(self.TEAM_PLAYERS)
                .select("*")
                .eq("team_id", team_id)
                .eq("player_id", player_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def update_captain_status(
        self, team_id: int, player_id: int, is_captain: bool
    ) -> dict[str, Any] | None:
        """Set the captain flag for a team player and return the updated row."""
        with handle_db_errors():
            response = (
                self.client.table(self.TEAM_PLAYERS)
                .update({"is_captain": is_captain})
                .eq("team_id", team_id)
                .eq("player_id", player_id)
                .execute()
            )
        return self._row(response)

    def update_vice_captain_status(
        self, team_id: int, player_id: int, is_vice_captain: bool
    ) -> dict[str, Any] | None:
        """Set the vice-captain flag for a team player and return the updated row."""
        with handle_db_errors():
            response = (
                self.client.table(self.TEAM_PLAYERS)
                .update({"is_vice_captain": is_vice_captain})
                .eq("team_id", team_id)
                .eq("player_id", player_id)
                .execute()
            )
        return self._row(response)

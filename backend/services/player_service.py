"""Player-related business logic."""

from __future__ import annotations

from typing import Any

from dao import PlayerDAO
from exceptions import PlayerNotFoundError


class PlayerService:
    """Coordinates player reads/filters and existence validation via ``PlayerDAO``."""

    def __init__(self, player_dao: PlayerDAO | None = None) -> None:
        self._players = player_dao or PlayerDAO()

    def list_players(
        self,
        role: str | None = None,
        search: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return players, optionally filtered by ``role`` or name ``search``."""
        if role:
            return self._players.get_players_by_role(role)
        if search:
            return self._players.search_players(search)
        return self._players.get_all_players()

    def get_player(self, player_id: int) -> dict[str, Any]:
        """Return a single player or raise ``PlayerNotFoundError``."""
        player = self._players.get_player_by_id(player_id)
        if player is None:
            raise PlayerNotFoundError(f"player {player_id} not found")
        return player

    def create_player(
        self,
        name: str,
        role: str,
        price: float,
        country: str,
    ) -> dict[str, Any] | None:
        """Create a new player."""
        return self._players.create_player(name, role, price, country)

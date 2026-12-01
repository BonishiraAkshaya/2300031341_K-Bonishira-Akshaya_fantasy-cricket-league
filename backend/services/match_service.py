"""Match-related business logic."""

from __future__ import annotations

from typing import Any

from dao import MatchDAO
from exceptions import MatchNotFoundError

# Only an upcoming match is open for fantasy team selection. These are the
# statuses already defined by the database -- no new statuses are introduced.
SELECTABLE_MATCH_STATUSES = frozenset({"UPCOMING"})


class MatchService:
    """Coordinates match reads and validation via ``MatchDAO``."""

    def __init__(self, match_dao: MatchDAO | None = None) -> None:
        self._matches = match_dao or MatchDAO()

    def list_matches(self, status: str | None = None) -> list[dict[str, Any]]:
        """Return matches, optionally filtered by ``status``."""
        if status:
            return self._matches.get_matches_by_status(status)
        return self._matches.get_all_matches()

    def list_upcoming_matches(self) -> list[dict[str, Any]]:
        """Return matches with status ``UPCOMING``."""
        return self._matches.get_upcoming_matches()

    def list_completed_matches(self) -> list[dict[str, Any]]:
        """Return matches with status ``COMPLETED``."""
        return self._matches.get_completed_matches()

    def get_match(self, match_id: int) -> dict[str, Any]:
        """Return a single match or raise ``MatchNotFoundError``."""
        match = self._matches.get_match_by_id(match_id)
        if match is None:
            raise MatchNotFoundError(f"match {match_id} not found")
        return match

    def is_selectable(self, match: dict[str, Any]) -> bool:
        """Whether fantasy teams may be created/edited for ``match``."""
        return match.get("status") in SELECTABLE_MATCH_STATUSES

    def create_match(
        self,
        team_a: str,
        team_b: str,
        match_date: str,
        status: str = "UPCOMING",
        venue: str | None = None,
    ) -> dict[str, Any] | None:
        """Create a new match."""
        return self._matches.create_match(team_a, team_b, match_date, status, venue)

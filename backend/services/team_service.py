"""Fantasy team business rules.

This is the heart of Phase 4. All team-composition rules live here so they are
enforced no matter which route (or later AI service) calls into it:

* a user may only touch their own teams (ownership comes from the JWT);
* a team belongs to a match that exists and is open for selection;
* a team may hold at most ``settings.TEAM_SIZE`` players, without duplicates;
* the total player price must not exceed ``settings.FANTASY_BUDGET``;
* role distribution must respect ``settings.ROLE_LIMITS``;
* a team has exactly one captain and one vice-captain, and they differ.

The DAO only performs the underlying database operations -- no rule logic.
"""

from __future__ import annotations

from typing import Any

from config import settings
from dao import PlayerDAO, TeamDAO
from exceptions import (
    BudgetExceededError,
    CaptainNotInTeamError,
    CaptainViceCaptainConflictError,
    DuplicatePlayerError,
    InvalidMatchStatusError,
    InvalidRoleCompositionError,
    MatchNotFoundError,
    MaximumPlayersError,
    PlayerNotFoundError,
    TeamNotFoundError,
    UnauthorizedTeamAccessError,
    ViceCaptainNotInTeamError,
)
from services.match_service import MatchService

# Money comparison tolerance to avoid float rounding surprises.
_EPSILON = 1e-9


class TeamService:
    """Enforces the fantasy-team rules and delegates storage to the DAOs."""

    def __init__(
        self,
        team_dao: TeamDAO | None = None,
        player_dao: PlayerDAO | None = None,
        match_service: MatchService | None = None,
    ) -> None:
        self._teams = team_dao or TeamDAO()
        self._players = player_dao or PlayerDAO()
        self._matches = match_service or MatchService()

    # --- internal helpers ----------------------------------------------------

    def _get_owned_team(self, team_id: int, user_id: int) -> dict[str, Any]:
        """Return ``team_id`` if it belongs to ``user_id``, else raise.

        Ownership is checked against the authenticated user id, never against a
        client-supplied value.
        """
        team = self._teams.get_team_by_id(team_id)
        if team is None:
            raise TeamNotFoundError(f"team {team_id} not found")
        if team["user_id"] != user_id:
            raise UnauthorizedTeamAccessError(
                "you do not have access to this fantasy team"
            )
        return team

    def _load_selected(self, team_id: int) -> list[dict[str, Any]]:
        """Return the team's players, combining join rows with player details."""
        selected: list[dict[str, Any]] = []
        for link in self._teams.get_team_players(team_id):
            player = self._players.get_player_by_id(link["player_id"])
            if player is None:
                continue
            selected.append(
                {
                    "player_id": player["player_id"],
                    "name": player["name"],
                    "role": player["role"],
                    "price": float(player["price"]),
                    "country": player["country"],
                    "is_captain": bool(link["is_captain"]),
                    "is_vice_captain": bool(link["is_vice_captain"]),
                }
            )
        return selected

    @staticmethod
    def _summarize(
        selected: list[dict[str, Any]],
    ) -> tuple[float, dict[str, int]]:
        """Return ``(total_price, role_counts)`` for the selected players."""
        total = round(sum(player["price"] for player in selected), 2)
        counts: dict[str, int] = {role: 0 for role in settings.ROLE_LIMITS}
        for player in selected:
            counts[player["role"]] = counts.get(player["role"], 0) + 1
        return total, counts

    # --- team lifecycle ------------------------------------------------------

    def create_team(
        self, user_id: int, team_name: str, match_id: int
    ) -> dict[str, Any] | None:
        """Create a fantasy team for the authenticated user."""
        match = self._matches.get_match(match_id)  # raises MatchNotFoundError
        if not self._matches.is_selectable(match):
            raise InvalidMatchStatusError(
                f"match {match_id} has status '{match['status']}' and is not "
                "open for fantasy team selection"
            )
        return self._teams.create_team(user_id, match_id, team_name)

    def list_user_teams(self, user_id: int) -> list[dict[str, Any]]:
        """Return only the teams that belong to ``user_id``."""
        return self._teams.get_teams_by_user(user_id)

    def get_team_detail(self, team_id: int, user_id: int) -> dict[str, Any]:
        """Return a full team view (players, captain, match, validation)."""
        team = self._get_owned_team(team_id, user_id)
        selected = self._load_selected(team_id)
        validation = self.validate_team(team_id, user_id)
        try:
            match = self._matches.get_match(team["match_id"])
        except MatchNotFoundError:
            match = None
        return {
            "team_id": team["team_id"],
            "user_id": team["user_id"],
            "match_id": team["match_id"],
            "team_name": team["team_name"],
            "created_at": team["created_at"],
            "players": selected,
            "captain": validation["captain"],
            "vice_captain": validation["vice_captain"],
            "match": match,
            "validation": validation,
        }

    # --- player selection ----------------------------------------------------

    def add_player(
        self, team_id: int, player_id: int, user_id: int
    ) -> dict[str, Any] | None:
        """Add a player to a team after checking every composition rule."""
        self._get_owned_team(team_id, user_id)

        player = self._players.get_player_by_id(player_id)
        if player is None:
            raise PlayerNotFoundError(f"player {player_id} not found")

        if self._teams.get_team_player(team_id, player_id) is not None:
            raise DuplicatePlayerError(f"player {player_id} is already in the team")

        selected = self._load_selected(team_id)
        if len(selected) >= settings.TEAM_SIZE:
            raise MaximumPlayersError(
                f"the team already has the maximum of {settings.TEAM_SIZE} players"
            )

        total, role_counts = self._summarize(selected)
        new_total = round(total + float(player["price"]), 2)
        if new_total > settings.FANTASY_BUDGET + _EPSILON:
            raise BudgetExceededError(
                f"adding this player would use {new_total} of the "
                f"{settings.FANTASY_BUDGET} budget"
            )

        role = player["role"]
        max_for_role = settings.ROLE_LIMITS.get(role, (0, settings.TEAM_SIZE))[1]
        if role_counts.get(role, 0) + 1 > max_for_role:
            raise InvalidRoleCompositionError(
                f"too many {role} players (maximum {max_for_role})"
            )

        return self._teams.add_player_to_team(team_id, player_id)

    def remove_player(self, team_id: int, player_id: int, user_id: int) -> dict[str, Any]:
        """Remove a player from a team (must be in the team to begin with)."""
        self._get_owned_team(team_id, user_id)
        if self._teams.get_team_player(team_id, player_id) is None:
            raise PlayerNotFoundError(f"player {player_id} is not in team {team_id}")
        self._teams.remove_player_from_team(team_id, player_id)
        return {"removed": True, "player_id": player_id, "team_id": team_id}

    # --- captain / vice-captain ---------------------------------------------

    def _clear_other_flags(
        self, team_id: int, flag: str, keep_player_id: int
    ) -> None:
        """Unset ``flag`` for every team player except ``keep_player_id``."""
        for link in self._teams.get_team_players(team_id):
            if not link[flag] or link["player_id"] == keep_player_id:
                continue
            if flag == "is_captain":
                self._teams.update_captain_status(team_id, link["player_id"], False)
            else:
                self._teams.update_vice_captain_status(
                    team_id, link["player_id"], False
                )

    def set_captain(self, team_id: int, player_id: int, user_id: int) -> dict[str, Any]:
        """Designate ``player_id`` as the team's (single) captain."""
        self._get_owned_team(team_id, user_id)
        link = self._teams.get_team_player(team_id, player_id)
        if link is None:
            raise CaptainNotInTeamError(
                f"player {player_id} is not in team {team_id} and cannot be captain"
            )
        if link.get("is_vice_captain"):
            raise CaptainViceCaptainConflictError(
                "a player cannot be both captain and vice-captain"
            )
        self._clear_other_flags(team_id, "is_captain", player_id)
        self._teams.update_captain_status(team_id, player_id, True)
        return self.get_team_detail(team_id, user_id)

    def set_vice_captain(
        self, team_id: int, player_id: int, user_id: int
    ) -> dict[str, Any]:
        """Designate ``player_id`` as the team's (single) vice-captain."""
        self._get_owned_team(team_id, user_id)
        link = self._teams.get_team_player(team_id, player_id)
        if link is None:
            raise ViceCaptainNotInTeamError(
                f"player {player_id} is not in team {team_id} and cannot be "
                "vice-captain"
            )
        if link.get("is_captain"):
            raise CaptainViceCaptainConflictError(
                "a player cannot be both captain and vice-captain"
            )
        self._clear_other_flags(team_id, "is_vice_captain", player_id)
        self._teams.update_vice_captain_status(team_id, player_id, True)
        return self.get_team_detail(team_id, user_id)

    # --- validation ----------------------------------------------------------

    @classmethod
    def validate_selection(cls, selected: list[dict[str, Any]]) -> dict[str, Any]:
        """Return a structured validity report for a candidate selection.

        The SAME composition rules are applied whether the players come from a
        persisted fantasy team (see :meth:`validate_team`) or from elsewhere
        (e.g. the Phase 6 AI recommendation). Extracting the rules here means
        they are defined once and can never drift between the two callers.

        ``selected`` is a list of dicts that must expose ``player_id``, ``name``,
        ``role``, ``price``, ``is_captain`` and ``is_vice_captain``.
        """
        total, role_counts = cls._summarize(selected)
        errors: list[str] = []

        if len(selected) != settings.TEAM_SIZE:
            errors.append(
                f"team must contain exactly {settings.TEAM_SIZE} players "
                f"(currently {len(selected)})"
            )

        if total > settings.FANTASY_BUDGET + _EPSILON:
            errors.append(
                f"budget exceeded: used {total} of {settings.FANTASY_BUDGET}"
            )

        for role, (minimum, maximum) in settings.ROLE_LIMITS.items():
            count = role_counts.get(role, 0)
            if count < minimum:
                errors.append(
                    f"not enough {role} players (need at least {minimum}, have {count})"
                )
            elif count > maximum:
                errors.append(
                    f"too many {role} players (maximum {maximum}, have {count})"
                )

        captains = [p for p in selected if p["is_captain"]]
        vice_captains = [p for p in selected if p["is_vice_captain"]]
        if len(captains) != 1:
            errors.append("team must have exactly one captain")
        if len(vice_captains) != 1:
            errors.append("team must have exactly one vice-captain")
        if (
            len(captains) == 1
            and len(vice_captains) == 1
            and captains[0]["player_id"] == vice_captains[0]["player_id"]
        ):
            errors.append("captain and vice-captain must be different players")

        return {
            "valid": not errors,
            "player_count": len(selected),
            "budget_used": total,
            "budget_remaining": round(settings.FANTASY_BUDGET - total, 2),
            "captain": captains[0]["name"] if len(captains) == 1 else None,
            "vice_captain": (
                vice_captains[0]["name"] if len(vice_captains) == 1 else None
            ),
            "role_summary": role_counts,
            "errors": errors,
        }

    def validate_team(self, team_id: int, user_id: int) -> dict[str, Any]:
        """Return a structured validity report for a fantasy team."""
        self._get_owned_team(team_id, user_id)
        selected = self._load_selected(team_id)
        return self.validate_selection(selected)

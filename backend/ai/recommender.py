"""Explainable fantasy-team recommendation (Phase 6).

Given a pool of players that have **already been evaluated** by the Phase 5 AI
layer (predicted fantasy points, recent form, consistency and a risk level),
this module:

1. scores every player with a transparent, config-weighted formula
   (:func:`score_candidates`);
2. builds the **best valid XI** under the existing fantasy rules -- team size,
   budget and role limits (:func:`build_xi`);
3. picks a captain and vice-captain from that XI (:func:`choose_captain_vice`).

Everything here is pure, deterministic logic on plain dicts: it never touches
the database and never runs the model, which keeps it trivial to unit-test and
to explain. The composition rules themselves are NOT re-implemented here -- the
final team is verified with ``TeamService.validate_selection`` so there is a
single source of truth for the rules.
"""

from __future__ import annotations

from typing import Any

from config import settings
from exceptions import InsufficientPlayersError

# Money comparison tolerance to avoid float rounding surprises.
_EPSILON = 1e-9

# Bounded risk factors applied to a player's weighted score. Risk REDUCES but
# never removes a player's contribution: a HIGH-risk player only loses 15%, so a
# high-predicted-points player can still be recommended (Phase 6 spec: do not
# automatically exclude high-risk players). LOW/MEDIUM/HIGH mirror the Phase 5
# risk levels.
RISK_FACTOR: dict[str, float] = {
    "LOW": 1.00,
    "MEDIUM": 0.95,
    "HIGH": 0.85,
}


def _weights() -> tuple[float, float, float, float]:
    """Return the four scoring weights from the shared configuration."""
    return (
        settings.AI_WEIGHT_PREDICTED_POINTS,
        settings.AI_WEIGHT_RECENT_FORM,
        settings.AI_WEIGHT_CONSISTENCY,
        settings.AI_WEIGHT_VALUE,
    )


def _player_reason(player: dict[str, Any]) -> str:
    """A short, data-derived reason for selecting a player."""
    points = player["predicted_points"]
    risk = player["risk_level"]
    if risk == "LOW":
        return (
            f"Strong predicted {points:.1f} points with consistent recent form "
            "and low risk."
        )
    if risk == "MEDIUM":
        return (
            f"Solid predicted {points:.1f} points; some recent variability "
            "accepted for the upside."
        )
    return (
        f"High predicted {points:.1f} points but volatile form - included for "
        "its upside rather than consistency."
    )


def score_candidates(
    candidates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Attach a ``recommendation_score`` and ``reason`` to every candidate.

    Scoring formula (documented in ``docs/ai.md``):

        points_norm = predicted_points / max(predicted_points)         in [0,1]
        form_norm   = recent_average_points / max(recent_average_points)
        value_norm  = (predicted_points / price) / max(predicted_points / price)

        base_score  = 100 * (
              AI_WEIGHT_PREDICTED_POINTS * points_norm
            + AI_WEIGHT_RECENT_FORM      * form_norm
            + AI_WEIGHT_CONSISTENCY      * consistency_score
            + AI_WEIGHT_VALUE            * value_norm
        )
        recommendation_score = base_score * RISK_FACTOR[risk_level]

    Every component is normalised to ``[0, 1]`` against the best candidate so
    the config weights (which sum to 1.0) combine them on a common scale. The
    weights already exist in ``config.py`` (``AI_WEIGHT_*``); no new arbitrary
    numbers are introduced, except the bounded risk factors above.
    """
    if not candidates:
        return []

    max_points = max(c["predicted_points"] for c in candidates) or 1.0
    max_form = max(c["recent_average_points"] for c in candidates) or 1.0
    max_value = (
        max(
            (c["predicted_points"] / c["price"] for c in candidates if c["price"] > 0),
            default=0.0,
        )
        or 1.0
    )

    w_points, w_form, w_consistency, w_value = _weights()
    scored: list[dict[str, Any]] = []
    for player in candidates:
        points = float(player["predicted_points"])
        points_norm = points / max_points
        form_norm = float(player["recent_average_points"]) / max_form
        consistency = float(player["consistency_score"])
        value_norm = (
            (points / float(player["price"])) / max_value
            if float(player["price"]) > 0
            else 0.0
        )
        base = 100.0 * (
            w_points * points_norm
            + w_form * form_norm
            + w_consistency * consistency
            + w_value * value_norm
        )
        factor = RISK_FACTOR.get(player["risk_level"], 1.0)
        scored.append(
            {
                **player,
                "recommendation_score": round(base * factor, 2),
                "reason": _player_reason(player),
            }
        )
    return scored


def _role_buckets(
    candidates: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """Group candidates by role, each bucket sorted cheapest first."""
    buckets: dict[str, list[dict[str, Any]]] = {}
    for player in candidates:
        buckets.setdefault(player["role"], []).append(player)
    for role in buckets:
        buckets[role].sort(key=lambda p: (p["price"], p["player_id"]))
    return buckets


def _cheapest_completion_cost(
    counts: dict[str, int],
    slots_left: int,
    buckets: dict[str, list[dict[str, Any]]],
    all_by_price: list[dict[str, Any]],
    role_limits: dict[str, tuple[int, int]],
    used_ids: set[int],
) -> float | None:
    """Cheapest possible price to fill ``slots_left`` slots from this state.

    Returns ``None`` when the remaining slots cannot be filled while meeting
    every role minimum. Used both to prove initial feasibility and, during the
    greedy build, to make sure each pick leaves a still-completable team.
    """
    needs = {
        role: max(0, minimum - counts.get(role, 0))
        for role, (minimum, _maximum) in role_limits.items()
    }
    if sum(needs.values()) > slots_left:
        return None

    taken = set(used_ids)
    counts = dict(counts)
    cost = 0.0
    filled = 0

    # 1. Satisfy the remaining role minimums with the cheapest players.
    for role, need in needs.items():
        picked = 0
        for player in buckets.get(role, []):
            if picked >= need:
                break
            if player["player_id"] in taken:
                continue
            taken.add(player["player_id"])
            cost += player["price"]
            picked += 1
            filled += 1
            counts[role] = counts.get(role, 0) + 1
        if picked < need:
            return None

    # 2. Fill any leftover slots with the cheapest players overall (role max
    #    still applies).
    for player in all_by_price:
        if filled >= slots_left:
            break
        if player["player_id"] in taken:
            continue
        role = player["role"]
        if counts.get(role, 0) >= role_limits[role][1]:
            continue
        taken.add(player["player_id"])
        cost += player["price"]
        filled += 1
        counts[role] = counts.get(role, 0) + 1

    if filled < slots_left:
        return None
    return cost


def build_xi(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build the best valid XI from scored candidates.

    A feasibility-checked greedy: candidates are visited best-score-first, and a
    player is only taken if the team can still be completed validly from that
    point (enough remaining slots for the unmet role minimums, and enough budget
    for the cheapest possible completion). This guarantees a valid team whenever
    one exists, without needing an optimisation library.

    Raises ``InsufficientPlayersError`` when no valid team is possible.
    """
    team_size = settings.TEAM_SIZE
    budget = settings.FANTASY_BUDGET
    role_limits = settings.ROLE_LIMITS

    buckets = _role_buckets(candidates)
    all_by_price = sorted(candidates, key=lambda p: (p["price"], p["player_id"]))

    # Prove up-front that a valid team is even possible; give a precise error.
    min_cost = _cheapest_completion_cost({}, team_size, buckets, all_by_price, role_limits, set())
    if min_cost is None:
        raise InsufficientPlayersError(
            "not enough eligible players to satisfy the team size and role limits"
        )
    if min_cost > budget + _EPSILON:
        raise InsufficientPlayersError(
            f"the cheapest valid team costs {round(min_cost, 2)} which exceeds "
            f"the budget of {budget}"
        )

    ordered = sorted(
        candidates,
        key=lambda p: (-p["recommendation_score"], p["price"], p["player_id"]),
    )

    selected: list[dict[str, Any]] = []
    selected_ids: set[int] = set()
    counts: dict[str, int] = {role: 0 for role in role_limits}
    spent = 0.0

    while len(selected) < team_size:
        pick: dict[str, Any] | None = None
        for player in ordered:
            if player["player_id"] in selected_ids:
                continue
            role = player["role"]
            if counts.get(role, 0) >= role_limits[role][1]:
                continue
            new_spent = round(spent + player["price"], 2)
            if new_spent > budget + _EPSILON:
                continue

            new_counts = dict(counts)
            new_counts[role] = new_counts.get(role, 0) + 1
            slots_left = team_size - (len(selected) + 1)
            completion = _cheapest_completion_cost(
                new_counts,
                slots_left,
                buckets,
                all_by_price,
                role_limits,
                selected_ids | {player["player_id"]},
            )
            if completion is None:
                continue
            if new_spent + completion > budget + _EPSILON:
                continue
            pick = player
            break

        if pick is None:
            raise InsufficientPlayersError(
                "could not build a valid team under the current constraints"
            )

        selected.append(pick)
        selected_ids.add(pick["player_id"])
        counts[pick["role"]] = counts.get(pick["role"], 0) + 1
        spent = round(spent + pick["price"], 2)

    return selected


def choose_captain_vice(
    selected: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any], str, str]:
    """Return ``(captain, vice_captain, captain_reason, vice_captain_reason)``.

    The captain is the selected player with the highest predicted points; ties
    are broken by consistency (lower risk) and then recent form. The
    vice-captain is the next strongest player on the same ranking. Both come
    from the XI and are guaranteed to differ.
    """
    if len(selected) < 2:
        raise InsufficientPlayersError(
            "at least two players are required to choose a captain and "
            "vice-captain"
        )

    ranked = sorted(
        selected,
        key=lambda p: (
            p["predicted_points"],
            p["consistency_score"],
            p["recent_average_points"],
        ),
        reverse=True,
    )
    captain, vice_captain = ranked[0], ranked[1]

    captain_reason = (
        f"Highest predicted fantasy points ({captain['predicted_points']:.1f}) "
        f"among the XI with {captain['risk_level'].lower()} risk and "
        f"{captain['recent_average_points']:.1f} recent points on average."
    )
    vice_reason = (
        f"Next strongest balanced pick ({vice_captain['predicted_points']:.1f} "
        f"predicted points, {vice_captain['risk_level'].lower()} risk, "
        f"{vice_captain['recent_average_points']:.1f} recent points on average)."
    )
    return captain, vice_captain, captain_reason, vice_reason


def overall_risk(selected: list[dict[str, Any]]) -> str:
    """Return the XI's aggregate risk level.

    Transparent rule: a team is only HIGH risk when a large share of its picks
    are unreliable, and reaches MEDIUM as soon as there is any HIGH-risk pick or
    several MEDIUM ones -- a single volatile player never dominates the verdict.
    """
    high = sum(1 for p in selected if p["risk_level"] == "HIGH")
    medium = sum(1 for p in selected if p["risk_level"] == "MEDIUM")
    if high >= 4:
        return "HIGH"
    if high >= 1 or medium >= 4:
        return "MEDIUM"
    return "LOW"

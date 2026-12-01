"""Feature engineering for fantasy-point prediction (Phase 5).

The training data comes from the EXISTING ``player_performance`` rows (no
separate synthetic dataset is created). A player's performances are ordered
oldest -> newest and a sliding window is used:

    features(history = performances 0..i-1)  ->  target = points of performance i

so the model learns "given what a player did before, how many fantasy points
will they score next". The exact same :func:`compute_features` function is used
when training and when serving a live prediction, so the two can never drift.

Only fields that actually exist (or are safely derived from them) are used --
no imaginary statistics are invented.
"""

from __future__ import annotations

from typing import Any

import numpy as np

# How many most-recent matches count as "recent form".
RECENT_WINDOW = 3

# The four roles defined by the database. Encoded to a fixed integer so the
# feature vector is stable between training and prediction.
ROLE_CATEGORIES: dict[str, int] = {
    "Batsman": 0,
    "Bowler": 1,
    "All-Rounder": 2,
    "Wicket-Keeper": 3,
}

# Order matters: it defines the column order of every feature matrix.
FEATURE_NAMES: list[str] = [
    "avg_runs",
    "avg_wickets",
    "avg_catches",
    "avg_sixes",
    "recent_form",      # mean fantasy points over the recent matches
    "last_points",      # fantasy points of the immediately preceding match
    "points_std",       # variation of all historical fantasy points
    "matches_played",   # how much history the estimate is based on
    "role_code",        # encoded player role
    "price",            # player price (proxy for expected quality)
]

TARGET_NAME = "fantasy_points"


def sort_history(
    rows: list[dict[str, Any]],
    match_date_by_id: dict[int, str] | None = None,
) -> list[dict[str, Any]]:
    """Return performance rows ordered oldest -> newest.

    Matches are ordered by their date when a ``match_date_by_id`` map is given,
    otherwise by the ``player_performance.id`` identity column (which is also
    insertion order and therefore chronological in the seed data).
    """
    if match_date_by_id:
        return sorted(
            rows,
            key=lambda r: (match_date_by_id.get(r["match_id"], ""), r["id"]),
        )
    return sorted(rows, key=lambda r: r["id"])


def _mean(rows: list[dict[str, Any]], field: str) -> float:
    """Mean of ``field`` over ``rows`` (0.0 for an empty list)."""
    if not rows:
        return 0.0
    return float(np.mean([float(r[field]) for r in rows]))


def compute_features(
    history: list[dict[str, Any]],
    player: dict[str, Any],
) -> dict[str, float]:
    """Build the feature dict for one prediction from a player's prior matches.

    ``history`` must be ordered oldest -> newest. The target match is NOT part
    of ``history`` -- every value here is derived from information available
    before the prediction is made.
    """
    recent = history[-RECENT_WINDOW:]
    points_all = [float(r["fantasy_points"]) for r in history]
    points_recent = [float(r["fantasy_points"]) for r in recent]

    return {
        "avg_runs": _mean(recent, "runs"),
        "avg_wickets": _mean(recent, "wickets"),
        "avg_catches": _mean(recent, "catches"),
        "avg_sixes": _mean(recent, "sixes"),
        "recent_form": float(np.mean(points_recent)) if points_recent else 0.0,
        "last_points": points_all[-1] if points_all else 0.0,
        "points_std": float(np.std(points_all)) if points_all else 0.0,
        "matches_played": float(len(history)),
        "role_code": float(ROLE_CATEGORIES.get(player.get("role"), -1)),
        "price": float(player.get("price", 0.0)),
    }


def build_training_data(
    performance_rows: list[dict[str, Any]],
    players_by_id: dict[int, dict[str, Any]],
    match_date_by_id: dict[int, str] | None = None,
    min_history: int = 1,
) -> tuple[list[dict[str, float]], list[float]]:
    """Turn raw performance rows into ``(feature_dicts, targets)``.

    ``min_history`` is how many prior matches are required before a sample is
    produced; with the default of 1 every performance except a player's first
    becomes one training sample.
    """
    by_player: dict[int, list[dict[str, Any]]] = {}
    for row in performance_rows:
        by_player.setdefault(row["player_id"], []).append(row)

    features: list[dict[str, float]] = []
    targets: list[float] = []

    for player_id, rows in by_player.items():
        player = players_by_id.get(player_id)
        if player is None:
            continue
        ordered = sort_history(rows, match_date_by_id)
        for index in range(min_history, len(ordered)):
            features.append(compute_features(ordered[:index], player))
            targets.append(float(ordered[index]["fantasy_points"]))

    return features, targets


def to_feature_matrix(feature_dicts: list[dict[str, float]]) -> np.ndarray:
    """Convert feature dicts into a 2-D array in :data:`FEATURE_NAMES` order."""
    return np.array(
        [[fd[name] for name in FEATURE_NAMES] for fd in feature_dicts],
        dtype=float,
    )

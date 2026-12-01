"""Player form metrics and explainable risk classification (Phase 5).

Everything here is derived from real database values (a player's fantasy-point
history) and from the model -- there are no arbitrary, unexplained scores.

Form (see :func:`compute_form`)
    * ``recent_points``          -- fantasy points of the last few matches.
    * ``recent_average_points``  -- mean of those recent points (recent form).
    * ``consistency_score``      -- 1 - coefficient of variation, clamped to
      [0, 1]; 1.0 means perfectly consistent, lower means more volatile.
    * ``matches_played``         -- how much history the numbers are based on.

Risk (see :func:`classify_risk`)
    A transparent rule table based on how much history exists and how volatile
    the scoring is (the coefficient of variation = std / mean):

        matches < 2 ...................... HIGH   (insufficient data)
        CV >= 0.75 ....................... HIGH   (very inconsistent)
        matches < 3 ...................... MEDIUM (limited data)
        CV >= 0.35 ....................... MEDIUM (moderately inconsistent)
        otherwise ........................ LOW    (consistent, enough data)

    The thresholds are constants so the behaviour is easy to audit and tune.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ai import feature_engineering as fe

# --- Documented thresholds ---------------------------------------------------
HIGH_CV_THRESHOLD = 0.75       # coefficient of variation at/above which risk is HIGH
LOW_CV_THRESHOLD = 0.35        # below this the player is considered consistent
MIN_MATCHES_FOR_MEDIUM_RISK = 2  # fewer matches -> HIGH (insufficient data)
MIN_MATCHES_FOR_LOW_RISK = 3     # fewer matches -> at most MEDIUM


def compute_form(
    history: list[dict[str, Any]],
    match_date_by_id: dict[int, str] | None = None,
) -> dict[str, Any]:
    """Return form/consistency metrics for a player's performance history."""
    ordered = fe.sort_history(history, match_date_by_id)
    points = [float(r["fantasy_points"]) for r in ordered]
    recent = points[-fe.RECENT_WINDOW:]

    matches = len(points)
    mean_all = float(np.mean(points)) if points else 0.0
    std_all = float(np.std(points)) if points else 0.0

    if mean_all > 0:
        cv = std_all / mean_all
        consistency = max(0.0, round(1.0 - min(cv, 1.0), 3))
    else:
        # All-zero history is "consistent" by definition; otherwise keep cv=0
        # and only claim consistency when there is no spread either.
        cv = 0.0
        consistency = 1.0 if std_all == 0 else 0.0

    return {
        "matches_played": matches,
        "recent_points": [round(p, 2) for p in recent],
        "recent_average_points": round(float(np.mean(recent)), 2) if recent else 0.0,
        "average_points": round(mean_all, 2),
        "points_std": round(std_all, 2),
        "coefficient_of_variation": round(cv, 3),
        "consistency_score": consistency,
    }


def classify_risk(form: dict[str, Any]) -> tuple[str, str]:
    """Return ``(risk_level, explanation)`` for the given form metrics."""
    matches = int(form["matches_played"])
    cv = float(form["coefficient_of_variation"])

    if matches < MIN_MATCHES_FOR_MEDIUM_RISK:
        return "HIGH", (
            f"insufficient historical data ({matches} match(es) available); "
            "the estimate is unreliable"
        )
    if cv >= HIGH_CV_THRESHOLD:
        return "HIGH", (
            f"highly variable scoring (coefficient of variation {cv:.2f}) "
            f"across {matches} matches"
        )
    if matches < MIN_MATCHES_FOR_LOW_RISK:
        return "MEDIUM", (
            f"limited historical data ({matches} matches); "
            "moderate reliability"
        )
    if cv >= LOW_CV_THRESHOLD:
        return "MEDIUM", (
            f"moderately variable scoring (coefficient of variation {cv:.2f}) "
            f"across {matches} matches"
        )
    return "LOW", (
        f"consistent scoring (coefficient of variation {cv:.2f}) "
        f"across {matches} matches"
    )

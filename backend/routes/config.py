"""Reference-configuration route (thin HTTP layer -> config.settings).

Exposes the project's fantasy rules (budget, team size, role limits) and
scoring multipliers so the frontend can display the SAME values the backend
enforces, instead of hardcoding a second copy. Read-only and public; the
backend stays the single source of truth and the final validator.
"""

from typing import Any

from fastapi import APIRouter

from config import settings

router = APIRouter(prefix="/api/config", tags=["Config"])


@router.get("", summary="Get the fantasy cricket rules and scoring configuration")
def get_config() -> dict[str, Any]:
    """Return the configured fantasy rules so the UI and backend agree."""
    return {
        "fantasy_budget": settings.FANTASY_BUDGET,
        "team_size": settings.TEAM_SIZE,
        "role_limits": {
            role: {"min": limits[0], "max": limits[1]}
            for role, limits in settings.ROLE_LIMITS.items()
        },
        "captain_multiplier": settings.CAPTAIN_MULTIPLIER,
        "vice_captain_multiplier": settings.VICE_CAPTAIN_MULTIPLIER,
        "points": {
            "per_run": settings.POINTS_PER_RUN,
            "per_six": settings.POINTS_PER_SIX,
            "per_wicket": settings.POINTS_PER_WICKET,
            "per_catch": settings.POINTS_PER_CATCH,
        },
    }

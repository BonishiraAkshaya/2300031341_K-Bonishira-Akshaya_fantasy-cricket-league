"""Points and leaderboard routes (thin HTTP layer -> PointsService).

The scoring and ranking logic already live in ``PointsService`` (Phase 4); this
module only exposes the leaderboard over HTTP so the frontend can render it.
The route contains no business logic.
"""

from typing import Any

from fastapi import APIRouter

from services import PointsService

router = APIRouter(prefix="/api/points", tags=["Points"])

_points = PointsService()


@router.get("/leaderboard", summary="Get the fantasy leaderboard")
def get_leaderboard(match_id: int | None = None) -> list[dict[str, Any]]:
    """Return ranked leaderboard entries (highest points first).

    Optionally filter to a single match with ``?match_id=``.
    """
    return _points.get_leaderboard(match_id)

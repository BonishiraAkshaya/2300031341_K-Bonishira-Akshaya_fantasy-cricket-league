"""AI Service: coordinates prediction and risk analysis (Phase 5).

This is the business layer for the AI feature. It validates the request,
gathers data through the existing DAOs, delegates the ML work to the ``ai``
package (feature engineering, model/predictor, risk) and persists the result.
It contains no raw Supabase queries and no model code of its own, keeping the
layered architecture intact:

    Route -> AIService -> ai (feature/model/predict/risk) + DAO -> Supabase
"""

from __future__ import annotations

import logging
from typing import Any

from ai import recommender
from ai import risk as risk_module
from ai.predictor import Predictor
from config import settings
from dao import MatchDAO, PerformanceDAO, PlayerDAO, PredictionDAO
from exceptions import (
    InsufficientHistoryError,
    InsufficientPlayersError,
    InvalidMatchStatusError,
    MatchNotFoundError,
    ModelUnavailableError,
    PlayerNotFoundError,
    PredictionFailedError,
    PredictionNotFoundError,
    RecommendationFailedError,
)
from services.match_service import MatchService
from services.team_service import TeamService

logger = logging.getLogger(__name__)

# Number of historical matches after which the data-sufficiency part of the
# confidence indicator is at its maximum.
MATCHES_FOR_FULL_CONFIDENCE = 5


class AIService:
    """Coordinates player prediction and risk analysis."""

    def __init__(
        self,
        player_dao: PlayerDAO | None = None,
        match_dao: MatchDAO | None = None,
        performance_dao: PerformanceDAO | None = None,
        prediction_dao: PredictionDAO | None = None,
        predictor: Predictor | None = None,
        match_service: MatchService | None = None,
    ) -> None:
        self._players = player_dao or PlayerDAO()
        self._matches = match_dao or MatchDAO()
        self._performance = performance_dao or PerformanceDAO()
        self._predictions = prediction_dao or PredictionDAO()
        self._predictor = predictor or Predictor()
        # Reuse the existing match rules (existence + which statuses are open for
        # selection) instead of duplicating them here.
        self._match_service = match_service or MatchService(self._matches)

    # --- Validation helpers -------------------------------------------------

    def _require_player(self, player_id: int) -> dict[str, Any]:
        """Return the player or raise ``PlayerNotFoundError``."""
        player = self._players.get_player_by_id(player_id)
        if player is None:
            raise PlayerNotFoundError(f"player {player_id} not found")
        return player

    def _require_match(self, match_id: int) -> dict[str, Any]:
        """Return the match or raise ``MatchNotFoundError``."""
        match = self._matches.get_match_by_id(match_id)
        if match is None:
            raise MatchNotFoundError(f"match {match_id} not found")
        return match

    def _match_date_map(self) -> dict[int, str]:
        """Map ``match_id -> match_date`` so history can be ordered reliably."""
        return {
            m["match_id"]: m["match_date"] for m in self._matches.get_all_matches()
        }

    def _confidence(self, form: dict[str, Any], metrics: dict[str, Any]) -> float:
        """A defensible, model-derived confidence indicator (0-100).

        It combines how well the model fits the (small) evaluation set with how
        much history the player has:

            quality     = clamp(R2, 0, 1)          # model fit, never assumed perfect
            data_factor = min(1, matches / 5)      # more history -> more trust
            confidence  = 100 * quality * (0.5 + 0.5 * data_factor)

        This is a model-quality / data-sufficiency indicator, NOT an invented
        statistical probability.
        """
        r2 = float(metrics.get("r2", 0.0) or 0.0)
        quality = max(0.0, min(1.0, r2))
        data_factor = min(1.0, form["matches_played"] / MATCHES_FOR_FULL_CONFIDENCE)
        return round(100.0 * quality * (0.5 + 0.5 * data_factor), 2)

    def _require_model(self) -> None:
        if not self._predictor.is_available():
            raise ModelUnavailableError(
                "the prediction model is unavailable; retrain it before predicting"
            )

    def _evaluate_player(
        self,
        player: dict[str, Any],
        history: list[dict[str, Any]],
        date_map: dict[int, str],
    ) -> tuple[float, dict[str, Any], str, str]:
        """Predict points and derive form + risk for one player.

        Shared by single-player prediction and the team recommendation so the
        two can never diverge.
        """
        predicted = self._predictor.predict_points(player, history, date_map)
        form = risk_module.compute_form(history, date_map)
        risk_level, explanation = risk_module.classify_risk(form)
        return predicted, form, risk_level, explanation

    # --- Public operations --------------------------------------------------

    def predict_player(self, player_id: int, match_id: int) -> dict[str, Any]:
        """Predict a player's fantasy points, store the result and return it."""
        player = self._require_player(player_id)
        self._require_match(match_id)
        self._require_model()

        history = self._performance.get_player_performance(player_id)
        if not history:
            raise InsufficientHistoryError(
                f"player {player_id} has no historical performance data"
            )

        date_map = self._match_date_map()
        try:
            predicted, form, risk_level, explanation = self._evaluate_player(
                player, history, date_map
            )
        except Exception as exc:  # noqa: BLE001 - never leak model internals
            logger.warning(
                "prediction failed for player %s: %s", player_id, type(exc).__name__
            )
            raise PredictionFailedError("the prediction could not be generated") from exc

        confidence = self._confidence(form, self._predictor.metrics)
        model_version = self._predictor.model_version or "unknown"

        stored = self._predictions.create_prediction(
            player_id, match_id, predicted, confidence, risk_level, model_version
        )
        if stored is None:
            raise PredictionFailedError("the prediction could not be stored")

        return {
            "prediction_id": stored["prediction_id"],
            "player_id": player_id,
            "match_id": match_id,
            "predicted_points": predicted,
            "confidence": confidence,
            "risk_level": risk_level,
            "risk_explanation": explanation,
            "model_version": model_version,
            "recent_average_points": form["recent_average_points"],
            "recent_points": form["recent_points"],
            "consistency_score": form["consistency_score"],
            "matches_played": form["matches_played"],
            "created_at": stored["created_at"],
        }

    def get_player_prediction(
        self, player_id: int, match_id: int
    ) -> dict[str, Any]:
        """Return the most recently stored prediction for a player/match."""
        self._require_player(player_id)
        self._require_match(match_id)

        stored = self._predictions.get_latest_prediction(player_id, match_id)
        if stored is None:
            raise PredictionNotFoundError(
                f"no stored prediction for player {player_id} in match {match_id}"
            )

        history = self._performance.get_player_performance(player_id)
        form = risk_module.compute_form(history, self._match_date_map())
        _, explanation = risk_module.classify_risk(form)

        return {
            "prediction_id": stored["prediction_id"],
            "player_id": player_id,
            "match_id": match_id,
            "predicted_points": float(stored["predicted_points"]),
            "confidence": float(stored["confidence"]),
            "risk_level": stored["risk_level"],
            "risk_explanation": explanation,
            "model_version": stored["model_version"],
            "recent_average_points": form["recent_average_points"],
            "recent_points": form["recent_points"],
            "consistency_score": form["consistency_score"],
            "matches_played": form["matches_played"],
            "created_at": stored["created_at"],
        }

    def get_player_risk(
        self, player_id: int, match_id: int | None = None
    ) -> dict[str, Any]:
        """Return a player's form and risk level (works without a stored row)."""
        player = self._require_player(player_id)
        if match_id is not None:
            self._require_match(match_id)

        history = self._performance.get_player_performance(player_id)
        date_map = self._match_date_map()
        form = risk_module.compute_form(history, date_map)
        risk_level, explanation = risk_module.classify_risk(form)

        predicted: float | None = None
        model_version: str | None = None
        if history and self._predictor.is_available():
            try:
                predicted = self._predictor.predict_points(player, history, date_map)
                model_version = self._predictor.model_version
            except Exception as exc:  # noqa: BLE001 - risk must stay available
                logger.warning(
                    "risk prediction skipped for player %s: %s",
                    player_id,
                    type(exc).__name__,
                )

        return {
            "player_id": player_id,
            "match_id": match_id,
            "risk_level": risk_level,
            "risk_explanation": explanation,
            "recent_average_points": form["recent_average_points"],
            "recent_points": form["recent_points"],
            "consistency_score": form["consistency_score"],
            "matches_played": form["matches_played"],
            "predicted_points": predicted,
            "model_version": model_version,
        }

    # --- Team recommendation (Phase 6) --------------------------------------

    def _build_candidates(
        self, date_map: dict[int, str]
    ) -> list[dict[str, Any]]:
        """Evaluate every player that has history into a recommendation candidate.

        Players with no historical data cannot be scored and are skipped. Every
        value comes from the Phase 5 AI layer (predicted points, form, risk) --
        no statistics are invented.
        """
        candidates: list[dict[str, Any]] = []
        for player in self._players.get_all_players():
            history = self._performance.get_player_performance(player["player_id"])
            if not history:
                continue
            try:
                predicted, form, risk_level, _ = self._evaluate_player(
                    player, history, date_map
                )
            except Exception as exc:  # noqa: BLE001 - skip unscoreable players
                logger.warning(
                    "skipping player %s in recommendation: %s",
                    player["player_id"],
                    type(exc).__name__,
                )
                continue
            candidates.append(
                {
                    "player_id": player["player_id"],
                    "name": player["name"],
                    "role": player["role"],
                    "price": float(player["price"]),
                    "predicted_points": predicted,
                    "risk_level": risk_level,
                    "recent_average_points": form["recent_average_points"],
                    "consistency_score": form["consistency_score"],
                    "matches_played": form["matches_played"],
                }
            )
        return candidates

    def recommend_team(self, match_id: int) -> dict[str, Any]:
        """Recommend a validated fantasy XI for a match (does not save a team).

        The flow mirrors the spec: validate the match, ensure the model is
        available, evaluate the players, score them, build the best valid XI
        under the existing rules, choose a captain and vice-captain, verify the
        result with ``TeamService`` and return it with an explanation. Nothing is
        persisted -- returning the recommendation keeps it separate from the
        user's own team-management workflow.
        """
        match = self._match_service.get_match(match_id)  # raises MatchNotFoundError
        if not self._match_service.is_selectable(match):
            raise InvalidMatchStatusError(
                f"match {match_id} has status '{match['status']}' and is not "
                "open for fantasy team recommendation"
            )
        self._require_model()

        date_map = self._match_date_map()
        candidates = self._build_candidates(date_map)
        if not candidates:
            raise InsufficientHistoryError(
                f"no players with historical data are available for match {match_id}"
            )

        scored = recommender.score_candidates(candidates)
        selected = recommender.build_xi(scored)  # raises InsufficientPlayersError

        captain, vice_captain, captain_reason, vice_reason = (
            recommender.choose_captain_vice(selected)
        )

        # Verify with the SAME rules the team endpoints use -- no duplication.
        report = TeamService.validate_selection(
            [
                {
                    "player_id": p["player_id"],
                    "name": p["name"],
                    "role": p["role"],
                    "price": p["price"],
                    "is_captain": p["player_id"] == captain["player_id"],
                    "is_vice_captain": p["player_id"] == vice_captain["player_id"],
                }
                for p in selected
            ]
        )
        if not report["valid"]:
            logger.error("recommended team failed validation: %s", report["errors"])
            raise RecommendationFailedError(
                "the recommended team did not satisfy the fantasy-team rules"
            )

        ordered = sorted(
            selected, key=lambda p: p["recommendation_score"], reverse=True
        )
        players = [
            {
                "player_id": p["player_id"],
                "name": p["name"],
                "role": p["role"],
                "price": p["price"],
                "predicted_points": p["predicted_points"],
                "risk_level": p["risk_level"],
                "recommendation_score": p["recommendation_score"],
                "reason": p["reason"],
            }
            for p in ordered
        ]

        predicted_total = round(
            sum(p["predicted_points"] for p in selected), 2
        )
        overall = recommender.overall_risk(selected)

        role_summary = report["role_summary"]
        roles_text = ", ".join(
            f"{count} {role}" for role, count in role_summary.items()
        )
        explanation = (
            f"The recommendation maximises a transparent, config-weighted score "
            f"(predicted points, recent form, consistency and value) while "
            f"respecting the fantasy rules. The XI ({roles_text}) costs "
            f"{report['budget_used']} of the {settings.FANTASY_BUDGET} budget "
            f"(remaining {report['budget_remaining']}) and predicts "
            f"{predicted_total} points. {captain['name']} is captain and "
            f"{vice_captain['name']} vice-captain (they score "
            f"{settings.CAPTAIN_MULTIPLIER}x and "
            f"{settings.VICE_CAPTAIN_MULTIPLIER}x when applied). Overall team "
            f"risk is {overall}. Recommendations use historical/sample data and "
            f"are not guaranteed predictions of a real match."
        )

        return {
            "match_id": match_id,
            "players": players,
            "total_cost": report["budget_used"],
            "remaining_budget": report["budget_remaining"],
            "predicted_total_points": predicted_total,
            "captain_id": captain["player_id"],
            "vice_captain_id": vice_captain["player_id"],
            "captain_reason": captain_reason,
            "vice_captain_reason": vice_reason,
            "overall_risk": overall,
            "role_summary": role_summary,
            "explanation": explanation,
        }

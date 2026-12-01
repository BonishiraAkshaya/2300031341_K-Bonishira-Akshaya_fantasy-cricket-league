"""Prediction data access (``predictions`` table).

Reserved for the future AI/ML feature. Only database operations live here --
no model is implemented in the DAO. The future AI Service will call this DAO
instead of querying Supabase directly.
"""

from typing import Any

from dao.base import BaseDAO, handle_db_errors


class PredictionDAO(BaseDAO):
    """CRUD and read operations for the ``predictions`` table."""

    TABLE = "predictions"

    def create_prediction(
        self,
        player_id: int,
        match_id: int,
        predicted_points: float,
        confidence: float,
        risk_level: str,
        model_version: str,
    ) -> dict[str, Any] | None:
        """Insert a prediction and return it."""
        payload = {
            "player_id": player_id,
            "match_id": match_id,
            "predicted_points": predicted_points,
            "confidence": confidence,
            "risk_level": risk_level,
            "model_version": model_version,
        }
        with handle_db_errors():
            response = self.client.table(self.TABLE).insert(payload).execute()
        return self._row(response)

    def get_prediction_by_id(self, prediction_id: int) -> dict[str, Any] | None:
        """Return a prediction by primary key, or ``None`` if missing."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("prediction_id", prediction_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def get_predictions_by_player(self, player_id: int) -> list[dict[str, Any]]:
        """Return every prediction for a player (newest first)."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("player_id", player_id)
                .order("created_at", desc=True)
                .execute()
            )
        return response.data or []

    def get_predictions_by_match(self, match_id: int) -> list[dict[str, Any]]:
        """Return every prediction for a match (newest first)."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("match_id", match_id)
                .order("created_at", desc=True)
                .execute()
            )
        return response.data or []

    def get_latest_prediction(
        self, player_id: int, match_id: int | None = None
    ) -> dict[str, Any] | None:
        """Return the most recent prediction for a player (optionally per match)."""
        with handle_db_errors():
            query = self.client.table(self.TABLE).select("*").eq("player_id", player_id)
            if match_id is not None:
                query = query.eq("match_id", match_id)
            response = (
                query.order("created_at", desc=True).limit(1).execute()
            )
        return self._row(response)

    def update_prediction(
        self, prediction_id: int, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Apply ``updates`` to a prediction and return the updated row."""
        if not updates:
            return self.get_prediction_by_id(prediction_id)
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .update(updates)
                .eq("prediction_id", prediction_id)
                .execute()
            )
        return self._row(response)

    def delete_prediction(self, prediction_id: int) -> bool:
        """Delete a prediction. Returns ``True`` if a row was removed."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .delete()
                .eq("prediction_id", prediction_id)
                .execute()
            )
        return bool(response.data)

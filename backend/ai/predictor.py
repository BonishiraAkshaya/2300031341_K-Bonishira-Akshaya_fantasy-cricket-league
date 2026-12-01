"""Serving-time predictions using the persisted fantasy-points model (Phase 5).

``Predictor`` is a thin wrapper around the saved bundle. It reuses the exact
feature computation from ``feature_engineering`` so a live prediction is built
from the same columns, in the same order, as training. The model is loaded
lazily and cached; it is never retrained during a request.
"""

from __future__ import annotations

from typing import Any

from ai import feature_engineering as fe
from ai import model as model_module


class Predictor:
    """Loads the trained model and turns a player's history into a prediction."""

    def __init__(self, model_path: Any | None = None) -> None:
        self._model_path = model_path or model_module.MODEL_PATH
        self._bundle: dict[str, Any] | None = None
        self._loaded = False

    def _get_bundle(self) -> dict[str, Any] | None:
        """Load and cache the model bundle (once per Predictor instance)."""
        if not self._loaded:
            self._bundle = model_module.load_bundle(self._model_path)
            self._loaded = True
        return self._bundle

    def is_available(self) -> bool:
        """Whether a trained model is on disk and can be loaded."""
        return model_module.bundle_exists(self._model_path)

    @property
    def model_version(self) -> str | None:
        """Version string of the loaded model, or ``None`` if unavailable."""
        bundle = self._get_bundle()
        return bundle["model_version"] if bundle else None

    @property
    def metrics(self) -> dict[str, Any]:
        """Evaluation metrics recorded when the model was trained."""
        bundle = self._get_bundle()
        return bundle["metrics"] if bundle else {}

    def predict_points(
        self,
        player: dict[str, Any],
        history: list[dict[str, Any]],
        match_date_by_id: dict[int, str] | None = None,
    ) -> float:
        """Predict a player's fantasy points for their next match.

        ``history`` is the player's prior performance rows; it is ordered
        oldest -> newest before the features are computed. The result is never
        negative (fantasy points cannot be negative).
        """
        bundle = self._get_bundle()
        if bundle is None:
            raise RuntimeError("prediction model is not available")

        ordered = fe.sort_history(history, match_date_by_id)
        features = fe.compute_features(ordered, player)
        matrix = fe.to_feature_matrix([features])
        value = float(bundle["model"].predict(matrix)[0])
        return max(0.0, round(value, 2))

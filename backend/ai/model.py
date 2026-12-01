"""Training, evaluation and persistence of the fantasy-points model (Phase 5).

Model choice
    A ``RandomForestRegressor`` -- a simple, explainable, non-deep-learning
    model that handles the small mixed feature set (averages, variation, an
    encoded role and a price) without feature scaling. The dataset is small
    (a few hundred samples), so the tree depth is capped to reduce overfitting.

Target variable
    ``fantasy_points`` scored in a player's NEXT match (learned from the
    features of the matches before it, see ``feature_engineering``).

Persistence
    The fitted model plus its metadata and evaluation metrics are stored as a
    single bundle with ``joblib`` under ``ai/models/``. Predictions load the
    saved bundle -- they never retrain per request. Re-run this module to
    retrain after the data changes::

        cd backend
        venv\\Scripts\\python.exe -m ai.model
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from ai import feature_engineering as fe

MODEL_DIR = Path(__file__).resolve().parent / "models"
MODEL_PATH = MODEL_DIR / "fantasy_points_model.pkl"

# Bumped whenever the model or its features change, so stored predictions can
# be traced back to the version that produced them.
MODEL_VERSION = "rf-v1"

RANDOM_STATE = 42
TEST_SIZE = 0.2
N_ESTIMATORS = 200
MAX_DEPTH = 6


def evaluate(
    model: RandomForestRegressor, X_test: np.ndarray, y_test: np.ndarray
) -> dict[str, float]:
    """Return the regression metrics used to judge the model.

    * MAE  (mean absolute error)  -- average size of the error, in fantasy
      points, so it is directly interpretable.
    * RMSE (root mean squared error) -- like MAE but penalises large misses.
    * R2   (coefficient of determination) -- share of the variance the model
      explains (1.0 is perfect, 0.0 is no better than predicting the mean).
    """
    predictions = model.predict(X_test)
    return {
        "mae": round(float(mean_absolute_error(y_test, predictions)), 2),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, predictions))), 2),
        "r2": round(float(r2_score(y_test, predictions)), 3),
    }


def train_model(features: np.ndarray, targets: np.ndarray) -> dict[str, Any]:
    """Fit the model on a train/test split and return a persistable bundle."""
    X = np.asarray(features, dtype=float)
    y = np.asarray(targets, dtype=float)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE
    )

    model = RandomForestRegressor(
        n_estimators=N_ESTIMATORS,
        max_depth=MAX_DEPTH,
        random_state=RANDOM_STATE,
    )
    model.fit(X_train, y_train)

    metrics = evaluate(model, X_test, y_test)
    metrics.update(
        {
            "n_samples": int(len(y)),
            "n_train": int(len(y_train)),
            "n_test": int(len(y_test)),
        }
    )

    return {
        "model": model,
        "feature_names": list(fe.FEATURE_NAMES),
        "model_version": MODEL_VERSION,
        "metrics": metrics,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }


def save_bundle(bundle: dict[str, Any], path: Path | str | None = None) -> Path:
    """Persist a model bundle to disk (creating the folder if needed)."""
    target = Path(path or MODEL_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, target)
    return target


def bundle_exists(path: Path | str | None = None) -> bool:
    """Whether a trained model bundle is present on disk."""
    return Path(path or MODEL_PATH).exists()


def load_bundle(path: Path | str | None = None) -> dict[str, Any] | None:
    """Load the persisted model bundle, or ``None`` if it has not been trained."""
    target = Path(path or MODEL_PATH)
    if not target.exists():
        return None
    return joblib.load(target)


def train_and_save(
    performance_rows: list[dict[str, Any]],
    players_by_id: dict[int, dict[str, Any]],
    match_date_by_id: dict[int, str] | None = None,
    path: Path | str | None = None,
) -> dict[str, Any]:
    """Build training data from performance rows, train the model and save it."""
    feature_dicts, targets = fe.build_training_data(
        performance_rows, players_by_id, match_date_by_id
    )
    if not feature_dicts:
        raise ValueError("no training samples could be built from the given data")

    bundle = train_model(fe.to_feature_matrix(feature_dicts), np.asarray(targets))
    save_bundle(bundle, path)
    return bundle


def train_from_database(path: Path | str | None = None) -> dict[str, Any]:
    """Retrain using the live database (the supported retrain path).

    Performance rows are collected through the existing DAO layer only -- no raw
    Supabase queries live in the AI module.
    """
    from dao import MatchDAO, PerformanceDAO, PlayerDAO

    players = PlayerDAO().get_all_players()
    players_by_id = {p["player_id"]: p for p in players}

    matches = MatchDAO().get_all_matches()
    match_date_by_id = {m["match_id"]: m["match_date"] for m in matches}

    performance_rows: list[dict[str, Any]] = []
    performance_dao = PerformanceDAO()
    for match in matches:
        performance_rows.extend(performance_dao.get_match_performance(match["match_id"]))

    return train_and_save(performance_rows, players_by_id, match_date_by_id, path)


if __name__ == "__main__":
    bundle = train_from_database()
    metrics = bundle["metrics"]
    print(f"Trained {bundle['model_version']} on {metrics['n_samples']} samples")
    print(f"  features : {', '.join(bundle['feature_names'])}")
    print(f"  MAE      : {metrics['mae']}")
    print(f"  RMSE     : {metrics['rmse']}")
    print(f"  R2       : {metrics['r2']}")
    print(f"  saved to : {MODEL_PATH}")

"""Phase 5 AI/ML tests.

Part 1 (no DB): feature engineering + model training/evaluation + predictor.
Part 2 (no DB): risk classification (LOW/MEDIUM/HIGH and insufficient data).
Part 3 (HTTP):  the three ``/api/ai`` endpoints, auth, validation and
                persistence, against the running server.

The model is trained by ``python -m ai.model`` before these tests run; Part 1
only fits an in-memory model (it never overwrites the persisted bundle). All
temporary rows created here are removed again so the seed data stays intact.

Usage:
    cd backend
    venv\\Scripts\\python.exe tests\\ai_tests.py
"""

from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

BASE_URL = "http://127.0.0.1:8000"
RISK_LEVELS = {"LOW", "MEDIUM", "HIGH"}

results: list[tuple[str, bool]] = []


def record(name: str, passed: bool, detail: str = "") -> None:
    results.append((name, passed))
    suffix = f"  ({detail})" if detail else ""
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}{suffix}")


def _load_seed_data() -> tuple[list[dict], dict[int, dict], dict[int, str], list[dict]]:
    """Return (performance_rows, players_by_id, match_date_by_id, matches)."""
    from dao import MatchDAO, PerformanceDAO, PlayerDAO

    players = PlayerDAO().get_all_players()
    players_by_id = {p["player_id"]: p for p in players}
    matches = MatchDAO().get_all_matches()
    match_date_by_id = {m["match_id"]: m["match_date"] for m in matches}

    performance_dao = PerformanceDAO()
    rows: list[dict] = []
    for match in matches:
        rows.extend(performance_dao.get_match_performance(match["match_id"]))
    return rows, players_by_id, match_date_by_id, matches


def ml_part() -> None:
    print("\n1. ML layer: features, training, evaluation, prediction")
    import numpy as np

    from ai import feature_engineering as fe
    from ai import model as model_module
    from ai.predictor import Predictor

    rows, players_by_id, match_date_by_id, _ = _load_seed_data()

    features, targets = fe.build_training_data(rows, players_by_id, match_date_by_id)
    record("training samples built from player_performance",
           len(features) == 160 and len(targets) == 160,
           f"features={len(features)} targets={len(targets)}")
    record("feature dicts contain exactly the documented features",
           set(features[0].keys()) == set(fe.FEATURE_NAMES))

    matrix = fe.to_feature_matrix(features)
    record("feature matrix shape == (n_samples, n_features)",
           matrix.shape == (len(features), len(fe.FEATURE_NAMES)), str(matrix.shape))

    bundle = model_module.train_model(matrix, np.asarray(targets))
    metrics = bundle["metrics"]
    record("bundle carries model_version", bundle["model_version"] == model_module.MODEL_VERSION,
           bundle["model_version"])
    record("metrics include MAE/RMSE/R2",
           all(k in metrics for k in ("mae", "rmse", "r2")))
    record("evaluation metrics are real numbers",
           all(isinstance(metrics[k], float) for k in ("mae", "rmse", "r2")),
           f"mae={metrics['mae']} rmse={metrics['rmse']} r2={metrics['r2']}")
    record("sample counts recorded", metrics["n_samples"] == len(targets),
           f"n_samples={metrics['n_samples']} n_train={metrics['n_train']} "
           f"n_test={metrics['n_test']}")

    prediction = float(bundle["model"].predict(matrix[:1])[0])
    record("in-memory model produces a numeric prediction",
           isinstance(prediction, float) and math.isfinite(prediction), f"{prediction:.2f}")

    # Persisted model (trained by `python -m ai.model`) loads and predicts.
    predictor = Predictor()
    record("persisted model is available", predictor.is_available())
    record("persisted model version matches the module constant",
           predictor.model_version == model_module.MODEL_VERSION, str(predictor.model_version))
    record("persisted model exposes metrics", "r2" in predictor.metrics)

    player_id = next(pid for pid in players_by_id if any(r["player_id"] == pid for r in rows))
    history = [r for r in rows if r["player_id"] == player_id]
    predicted = predictor.predict_points(players_by_id[player_id], history, match_date_by_id)
    record("predictor returns a numeric prediction", isinstance(predicted, float), f"{predicted:.2f}")
    record("prediction is non-negative", predicted >= 0.0, f"{predicted:.2f}")


def risk_part() -> None:
    print("\n2. Risk layer: LOW / MEDIUM / HIGH and insufficient data")
    from ai import risk as risk_module

    def history(points: list[float]) -> list[dict]:
        return [
            {"id": i + 1, "match_id": 100 + i, "fantasy_points": p}
            for i, p in enumerate(points)
        ]

    form = risk_module.compute_form(history([50, 52, 51, 49]))
    record("consistency_score in [0, 1]",
           0.0 <= form["consistency_score"] <= 1.0, str(form["consistency_score"]))
    record("recent_average_points computed",
           form["recent_average_points"] == round(sum([50, 52, 51, 49][-3:]) / 3, 2),
           str(form["recent_average_points"]))
    record("matches_played counted", form["matches_played"] == 4)

    low = risk_module.classify_risk(risk_module.compute_form(history([50, 52, 51, 49])))
    record("consistent player with enough history -> LOW", low[0] == "LOW", low[0])

    medium_data = risk_module.classify_risk(risk_module.compute_form(history([50, 50])))
    record("only 2 matches -> MEDIUM", medium_data[0] == "MEDIUM", medium_data[0])

    medium_cv = risk_module.classify_risk(risk_module.compute_form(history([20, 50, 80, 50])))
    record("moderate variation -> MEDIUM", medium_cv[0] == "MEDIUM", medium_cv[0])

    high_cv = risk_module.classify_risk(risk_module.compute_form(history([0, 0, 100, 0])))
    record("high variation -> HIGH", high_cv[0] == "HIGH", high_cv[0])

    high_single = risk_module.classify_risk(risk_module.compute_form(history([50])))
    record("one match only -> HIGH (insufficient data)", high_single[0] == "HIGH", high_single[0])

    high_empty = risk_module.classify_risk(risk_module.compute_form(history([])))
    record("no history -> HIGH (insufficient data)", high_empty[0] == "HIGH", high_empty[0])

    record("every risk level comes with an explanation",
           all(len(text) > 0 for _, text in (low, medium_data, medium_cv, high_cv, high_single, high_empty)))
    record("all classified levels are valid enum values",
           all(level in RISK_LEVELS for level, _ in
               (low, medium_data, medium_cv, high_cv, high_single, high_empty)))


def api_part() -> None:
    print("\n3. AI endpoints (HTTP)")
    from dao import PlayerDAO, PredictionDAO

    client = httpx.Client(base_url=BASE_URL, timeout=15.0)
    try:
        client.get("/")
    except httpx.HTTPError as exc:
        record("server reachable", False, f"{type(exc).__name__}: {exc}")
        client.close()
        return

    prediction_dao = PredictionDAO()
    player_dao = PlayerDAO()

    created_predictions: list[int] = []
    created_user_id: int | None = None
    temp_player_id: int | None = None

    try:
        # --- Auth required --------------------------------------------------
        unauth = client.get("/api/ai/player/1/risk")
        record("GET /api/ai/player/{id}/risk without auth -> 401", unauth.status_code == 401)
        unauth = client.post("/api/ai/predict-player", json={"player_id": 1, "match_id": 1})
        record("POST /api/ai/predict-player without auth -> 401", unauth.status_code == 401)

        # --- Register + login ----------------------------------------------
        stamp = int(time.time())
        email = f"phase5.ai.{stamp}@example.com"
        r = client.post("/api/auth/register",
                        json={"name": "Phase5 AI", "email": email, "password": "Secret123"})
        created_user_id = r.json().get("user_id") if r.status_code == 201 else None
        r = client.post("/api/auth/login", json={"email": email, "password": "Secret123"})
        token = r.json().get("access_token") if r.status_code == 200 else None
        record("temporary user registered and logged in", token is not None)

        headers = {"Authorization": f"Bearer {token}"}

        # --- Pick a seed player with history + a seed match -----------------
        players = client.get("/api/players").json()
        matches = client.get("/api/matches").json()
        seed_player_id = players[0]["player_id"]
        seed_match_id = matches[0]["match_id"]

        # --- Predict --------------------------------------------------------
        r = client.post("/api/ai/predict-player",
                        json={"player_id": seed_player_id, "match_id": seed_match_id},
                        headers=headers)
        body = r.json() if r.status_code == 201 else {}
        record("POST /api/ai/predict-player -> 201", r.status_code == 201, str(r.status_code))
        if r.status_code == 201:
            created_predictions.append(body["prediction_id"])
        record("response has the documented prediction fields",
               all(k in body for k in
                   ("prediction_id", "player_id", "match_id", "predicted_points",
                    "confidence", "risk_level", "risk_explanation", "model_version",
                    "recent_average_points", "recent_points", "consistency_score",
                    "matches_played", "created_at")),
               ",".join(sorted(body.keys())))
        record("predicted_points is numeric and non-negative",
               isinstance(body.get("predicted_points"), (int, float)) and body["predicted_points"] >= 0,
               str(body.get("predicted_points")))
        record("confidence within 0-100",
               isinstance(body.get("confidence"), (int, float)) and 0 <= body["confidence"] <= 100,
               str(body.get("confidence")))
        record("risk_level is a valid enum value", body.get("risk_level") in RISK_LEVELS,
               str(body.get("risk_level")))
        record("model_version present", isinstance(body.get("model_version"), str) and body["model_version"])

        # --- Persistence ----------------------------------------------------
        stored = prediction_dao.get_prediction_by_id(body["prediction_id"]) if body else None
        record("prediction persisted in the database",
               stored is not None and stored["player_id"] == seed_player_id)

        # --- GET stored prediction -----------------------------------------
        r = client.get(f"/api/ai/player/{seed_player_id}/prediction/{seed_match_id}", headers=headers)
        got = r.json() if r.status_code == 200 else {}
        record("GET stored prediction -> 200", r.status_code == 200, str(r.status_code))
        record("GET returns the stored prediction id",
               got.get("prediction_id") == (body.get("prediction_id") if body else None))

        # --- GET risk -------------------------------------------------------
        r = client.get(f"/api/ai/player/{seed_player_id}/risk", headers=headers)
        risk_body = r.json() if r.status_code == 200 else {}
        record("GET /api/ai/player/{id}/risk -> 200", r.status_code == 200, str(r.status_code))
        record("risk response has a valid risk_level",
               risk_body.get("risk_level") in RISK_LEVELS, str(risk_body.get("risk_level")))
        record("risk response includes recent_points list",
               isinstance(risk_body.get("recent_points"), list))

        # --- Invalid player / match ----------------------------------------
        r = client.post("/api/ai/predict-player",
                        json={"player_id": 99999999, "match_id": seed_match_id}, headers=headers)
        record("predict invalid player -> 404", r.status_code == 404, str(r.status_code))
        r = client.post("/api/ai/predict-player",
                        json={"player_id": seed_player_id, "match_id": 99999999}, headers=headers)
        record("predict invalid match -> 404", r.status_code == 404, str(r.status_code))
        r = client.post("/api/ai/predict-player",
                        json={"player_id": 0, "match_id": seed_match_id}, headers=headers)
        record("invalid payload (player_id <= 0) -> 422", r.status_code == 422, str(r.status_code))

        # --- Insufficient history ------------------------------------------
        temp = player_dao.create_player(f"Phase5 NoHist {stamp}", "Batsman", 7.0, "India")
        temp_player_id = temp["player_id"]
        r = client.post("/api/ai/predict-player",
                        json={"player_id": temp_player_id, "match_id": seed_match_id}, headers=headers)
        record("player without history -> 400 (insufficient data)", r.status_code == 400,
               str(r.status_code))
        r = client.get(f"/api/ai/player/{temp_player_id}/risk", headers=headers)
        record("risk for player without history still -> 200 (HIGH)",
               r.status_code == 200 and r.json().get("risk_level") == "HIGH",
               str(r.status_code))

        # --- OpenAPI registration ------------------------------------------
        spec = client.get("/openapi.json").json().get("paths", {})
        for path in ["/api/ai/predict-player",
                     "/api/ai/player/{player_id}/prediction/{match_id}",
                     "/api/ai/player/{player_id}/risk"]:
            record(f"OpenAPI registers {path}", path in spec)
    finally:
        for pid in created_predictions:
            prediction_dao.delete_prediction(pid)
        if temp_player_id is not None:
            player_dao.delete_player(temp_player_id)
        if created_user_id is not None:
            from dao import UserDAO

            UserDAO().delete_user(created_user_id)
        print(f"      cleaned up AI test data (predictions={len(created_predictions)}, "
              f"temp_player={temp_player_id})")
        client.close()


def main() -> int:
    print("Phase 5 AI/ML tests")
    print("=" * 60)
    ml_part()
    risk_part()
    api_part()

    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    print("\n" + "=" * 60)
    print(f"Result: {passed}/{total} checks passed")
    if passed != total:
        print("\nFailed checks:")
        for name, ok in results:
            if not ok:
                print(f"  - {name}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

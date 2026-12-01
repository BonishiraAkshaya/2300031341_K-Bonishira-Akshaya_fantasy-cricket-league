# AI/ML Design — Player Prediction & Risk Analysis

**AI-Powered Fantasy Cricket League System** — Phase 5.

This document describes the AI/ML foundation: how a player's **future fantasy
points** are predicted from their **historical performance**, how the result is
turned into an explainable **risk level**, and how all of it fits into the
existing layered architecture.

## 1. Where the AI lives

The AI feature does **not** change the project architecture — it only adds one
layer between the Service Layer and the DAO:

```text
React (future phase)
   -> FastAPI Route            (routes/ai.py — thin, validates input only)
      -> AIService             (services/ai_service.py — coordinates)
         -> ai/ feature_engineering + model + predictor + risk   (the ML code)
         -> DAO                (existing DAOs — the only DB access)
            -> Supabase PostgreSQL
```

Rules kept intact: routes hold no ML code, the AI package holds no raw Supabase
queries, and no AI code was mixed into the existing DAOs.

## 2. Data source

Training data comes from the **existing** `player_performance` table — no
separate synthetic dataset was created. The seed data provides 40 players × 5
completed matches = **200 performance rows**. Each player therefore has up to 5
historical rows to learn from.

A player's performances are ordered **oldest → newest** (by match date) and a
sliding window is used:

```text
features(performances 0..i-1)  ->  target = fantasy_points of performance i
```

So the model learns *"given what a player did before, how many fantasy points
will they score next"*. This yields **160 training samples** (40 players × 4
windows). The exact same `compute_features()` function is used at training time
and at prediction time, so the two can never drift.

## 3. Model

| Item | Value |
|------|-------|
| Algorithm | `RandomForestRegressor` (scikit-learn) |
| Model version | `rf-v1` |
| `n_estimators` | 200 |
| `max_depth` | 6 (capped to reduce overfitting on small data) |
| `random_state` | 42 (reproducible) |
| Train / test split | 80% / 20% (`random_state=42`) |
| Persistence | `joblib` → `backend/ai/models/fantasy_points_model.pkl` |

A Random Forest was chosen because it is simple, explainable and works well on a
small mixed feature set without feature scaling. No deep learning is used.

**Target variable:** `fantasy_points` scored in the player's **next** match.

## 4. Input features

Every feature is derived only from information available **before** the match
being predicted (no leakage). Features marked *recent* use the last
`RECENT_WINDOW = 3` matches.

| Feature | Description |
|---------|-------------|
| `avg_runs` | recent average runs |
| `avg_wickets` | recent average wickets |
| `avg_catches` | recent average catches |
| `avg_sixes` | recent average sixes |
| `recent_form` | recent average fantasy points |
| `last_points` | fantasy points of the immediately preceding match |
| `points_std` | standard deviation of all historical fantasy points (variation) |
| `matches_played` | amount of history the estimate is based on |
| `role_code` | encoded role (`Batsman`=0, `Bowler`=1, `All-Rounder`=2, `Wicket-Keeper`=3) |
| `price` | player price (proxy for expected quality) |

## 5. Evaluation metrics

Measured on the held-out 20% test split (32 samples), from a real run:

| Metric | Value | Meaning |
|--------|-------|---------|
| MAE | **19.27** | average error in fantasy points — a prediction is typically ~19 points off |
| RMSE | **24.51** | like MAE but penalises large misses more |
| R² | **0.121** | the model explains ~12% of the variance in fantasy points |

**Honest limitation:** this is a **small sample dataset** (160 samples, 5
matches per player). Fantasy cricket scoring is noisy by nature, so R² is low
and these numbers should be read as *"better than a naive guess, but far from
precise"*. The model is a demonstration of the full ML pipeline, not a
production-grade forecaster. Metrics are recomputed on every retrain — the
values above are the ones actually produced, not fabricated.

## 6. Risk analysis

Risk is a transparent rule table based on **how much history exists** and **how
volatile** the scoring is (`coefficient_of_variation = std / mean`):

| Condition | Level |
|-----------|-------|
| `matches_played < 2` | **HIGH** (insufficient data) |
| `CV ≥ 0.75` | **HIGH** (very inconsistent) |
| `matches_played < 3` | **MEDIUM** (limited data) |
| `CV ≥ 0.35` | **MEDIUM** (moderately inconsistent) |
| otherwise | **LOW** (consistent, enough data) |

Thresholds are constants in `ai/risk.py` so the behaviour is easy to audit.

## 7. Form indicator

Returned by the risk/form endpoints, all derived from real history:

| Field | Formula |
|-------|---------|
| `recent_points` | fantasy points of the last `RECENT_WINDOW` matches |
| `recent_average_points` | mean of `recent_points` |
| `consistency_score` | `1 - min(CV, 1)`, clamped to `[0, 1]` (1 = perfectly consistent) |
| `matches_played` | number of historical matches |

## 8. Confidence indicator

The `predictions.confidence` column is `NOT NULL (0–100)`, so a value must be
stored. To avoid inventing a fake probability, confidence is a documented
**model-quality / data-sufficiency indicator**:

```text
quality     = clamp(R2, 0, 1)                    # how well the model fits
data_factor = min(1, matches_played / 5)         # more history -> more trust
confidence  = 100 * quality * (0.5 + 0.5 * data_factor)
```

With `R2 = 0.121` and 5 historical matches this gives `confidence = 12.1` — a
low, honest number that reflects the small dataset. It is **not** a statistical
probability.

## 9. Persistent model & retraining

Predictions load the saved model bundle — they **never retrain per request**.
To retrain after the data changes:

```bash
cd backend
venv\Scripts\python.exe -m ai.model
```

This reads `players`, `matches` and `player_performance` **through the DAO
layer**, trains, evaluates and overwrites the bundle. The generated `.pkl` files
are git-ignored (`.gitignore` → `backend/ai/models/*.pkl`); the folder is kept
with a `.gitkeep`.

## 10. API endpoints

All three require a valid JWT (`Authorization: Bearer <token>`).

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/ai/predict-player` | Predict, store and return a player's fantasy points |
| `GET` | `/api/ai/player/{player_id}/prediction/{match_id}` | Latest stored prediction |
| `GET` | `/api/ai/player/{player_id}/risk` | Form metrics + risk level |

Error handling: player/match not found → `404`; insufficient history → `400`;
model not trained → `503`; invalid payload → `422`; missing/invalid token →
`401`. No stack traces, database internals or secrets are ever returned.

## 11. Files

| File | Responsibility |
|------|----------------|
| `backend/ai/feature_engineering.py` | Build features & sliding-window training data |
| `backend/ai/model.py` | Train, evaluate, persist, retrain |
| `backend/ai/predictor.py` | Load the model and serve predictions |
| `backend/ai/risk.py` | Form metrics + risk classification |
| `backend/services/ai_service.py` | Coordination / validation / persistence |
| `backend/routes/ai.py` | HTTP endpoints |
| `backend/schemas/ai.py` | Request/response schemas |
| `backend/tests/ai_tests.py` | Phase 5 tests |

## 12. Out of scope (future phases)

React UI, AI chatbot, AI team recommendation, automatic captain/vice-captain
selection, live cricket data, deep learning, external LLM integration,
notifications, mobile app and deployment are **not** part of Phase 5.

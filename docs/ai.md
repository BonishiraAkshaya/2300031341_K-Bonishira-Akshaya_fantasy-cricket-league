# AI/ML Design — Player Prediction, Risk & Team Recommendation

**AI-Powered Fantasy Cricket League System** — Phase 5 (prediction & risk) and
Phase 6 (fantasy-team recommendation).

This document describes the AI/ML foundation: how a player's **future fantasy
points** are predicted from their **historical performance**, how the result is
turned into an explainable **risk level**, and how the project turns those
predictions into an **optimal, rules-compliant fantasy XI** — all within the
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

All endpoints require a valid JWT (`Authorization: Bearer <token>`).

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/ai/predict-player` | Predict, store and return a player's fantasy points |
| `GET` | `/api/ai/player/{player_id}/prediction/{match_id}` | Latest stored prediction |
| `GET` | `/api/ai/player/{player_id}/risk` | Form metrics + risk level |
| `POST` | `/api/ai/recommend-team` | Recommend a validated fantasy XI for a match (Phase 6) |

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
| `backend/ai/recommender.py` | Phase 6 scoring, XI construction, captain/VC selection |
| `backend/services/ai_service.py` | Coordination / validation / persistence |
| `backend/routes/ai.py` | HTTP endpoints |
| `backend/schemas/ai.py` | Request/response schemas |
| `backend/tests/ai_tests.py` | Phase 5 tests |
| `backend/tests/recommendation_tests.py` | Phase 6 tests |

---

# Phase 6 — AI Fantasy Team Recommendation

The recommendation engine turns the Phase 5 player predictions into a **complete,
valid fantasy XI** for a chosen match. It is deliberately simple and fully
explainable: a transparent scoring formula plus a feasibility-checked greedy
search. There is **no** chatbot, external LLM, genetic algorithm,
linear-programming solver or deep learning.

## 12. Recommendation flow

```text
User selects match
   -> validate match + model available
   -> evaluate every player who has history (predicted points, form, risk)   [Phase 5]
   -> score each player (recommendation_score)
   -> build the best VALID XI under the existing rules
   -> choose captain and vice-captain from that XI
   -> verify the result with TeamService.validate_selection
   -> return the recommendation + explanation (nothing is saved)
```

`AIService.recommend_team()` orchestrates this, reusing the Phase 5 predictor and
risk modules for evaluation and the Phase 4 rules for validation. The route
(`POST /api/ai/recommend-team`) stays thin.

## 13. Recommendation score

Every component is **normalised to `[0, 1]` against the best candidate** so the
existing config weights (which sum to `1.0`) combine them on a common scale:

```text
points_norm = predicted_points        / max(predicted_points)
form_norm   = recent_average_points   / max(recent_average_points)
value_norm  = (predicted_points/price) / max(predicted_points/price)
consistency = consistency_score                          (already in [0, 1])

base_score = 100 * (
      AI_WEIGHT_PREDICTED_POINTS * points_norm     # 0.40
    + AI_WEIGHT_RECENT_FORM      * form_norm       # 0.25
    + AI_WEIGHT_CONSISTENCY      * consistency     # 0.20
    + AI_WEIGHT_VALUE            * value_norm      # 0.15
)

recommendation_score = base_score * RISK_FACTOR[risk_level]
```

The four weights are the **existing `AI_WEIGHT_*` values from `config.py`** — no
new arbitrary numbers are introduced. `RISK_FACTOR` is `LOW = 1.00`,
`MEDIUM = 0.95`, `HIGH = 0.85`.

## 14. How risk affects recommendations

Risk **reduces but never removes** a player's contribution: a HIGH-risk player
loses only 15% of their score, so a high-predicted-points player can still be
recommended (as the Phase 6 spec requires). The bounded multiplier keeps the
engine focused on expected points while still preferring reliability when scores
are close.

The **overall team risk** is a transparent rule over the XI:

| Condition | Overall risk |
|-----------|--------------|
| 4 or more HIGH-risk players | **HIGH** |
| at least 1 HIGH, or 4+ MEDIUM | **MEDIUM** |
| otherwise | **LOW** |

## 15. Budget and role constraints

`build_xi()` is a **feasibility-checked greedy**:

1. It first proves a valid team is possible (enough players per role and the
   cheapest valid XI fits the budget), raising `InsufficientPlayersError`
   otherwise.
2. Candidates are visited **best-score first**. A player is only taken when the
   team can **still be completed validly** from that point — enough remaining
   slots for the unmet role minimums, and enough budget for the cheapest possible
   completion. This guarantees a valid team whenever one exists and prefers the
   **best valid team** over the best unrestricted one.

The final XI is passed through `TeamService.validate_selection()` — the **same**
rules used by the team endpoints — so there is one source of truth for: exactly
`TEAM_SIZE` players, `FANTASY_BUDGET`, `ROLE_LIMITS` (min & max per role), no
duplicates, exactly one captain and one vice-captain, and different
captain/vice-captain.

## 16. Captain and vice-captain

The captain is the selected player with the **highest predicted points**; ties
are broken by consistency (lower risk) then recent form. The vice-captain is the
**next strongest** player by the same ranking. Both always come from the XI and
are guaranteed to differ. The response includes a `captain_reason` and
`vice_captain_reason` generated from the actual numbers, and notes that the
captain contributes `CAPTAIN_MULTIPLIER` (2.0×) and the vice-captain
`VICE_CAPTAIN_MULTIPLIER` (1.5×) when scoring is applied.

## 17. Example recommendation

Actual output for seed match **6 (Jaipur Jaguars vs Pune Pioneers)**:

```json
{
  "match_id": 6,
  "total_cost": 93.0,
  "remaining_budget": 7.0,
  "predicted_total_points": 774.57,
  "captain_id": 30,
  "vice_captain_id": 31,
  "overall_risk": "LOW",
  "role_summary": {"Wicket-Keeper": 1, "Batsman": 3, "All-Rounder": 4, "Bowler": 3}
}
```

A sample selected player entry:

```json
{
  "player_id": 30,
  "name": "Mason Boult",
  "role": "All-Rounder",
  "price": 10.0,
  "predicted_points": 85.68,
  "risk_level": "LOW",
  "recommendation_score": 90.92,
  "reason": "Strong predicted 85.7 points with consistent recent form and low risk."
}
```

`predicted_total_points` is the plain sum of the XI's predicted points (the
captain/vice-captain multipliers are described in the explanation text, not
folded into this total).

## 18. Current dataset limitations

* **Candidates are all players.** The schema has no per-match squad table, so
  every player with historical data is a candidate for every match — not only
  the eleven who will actually play.
* **Small, sample history.** Each player has at most 5 historical matches, so
  the underlying model is a pipeline demonstration (R² ≈ 0.12), not a precise
  forecaster.
* **No guarantees.** Recommendations are based on **historical/sample data** and
  are **not** guaranteed predictions of a real match outcome.
* **Nothing is saved.** The endpoint returns a suggestion only; the user still
  creates their team through the normal Phase 4 team workflow.

## 19. Out of scope

React UI, AI chatbot, external LLM, live cricket data, deep learning,
notifications, mobile app, deployment, genetic algorithms and
linear-programming solvers are **not** part of Phase 5/6.

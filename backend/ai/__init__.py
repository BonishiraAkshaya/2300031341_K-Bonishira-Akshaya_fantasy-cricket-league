"""AI/ML layer: player prediction and risk analysis (Phase 5).

Structure
    * ``feature_engineering`` -- turns raw performance rows into model features.
    * ``model``               -- trains, evaluates and persists the model.
    * ``predictor``           -- loads the model and serves predictions.
    * ``risk``                -- form metrics and explainable risk levels.

The AI layer contains no raw database access (that stays in the DAO layer) and
no HTTP concerns (that stays in the routes). The AI Service
(``services/ai_service.py``) coordinates these pieces with the DAOs.

Submodules are imported explicitly by their callers (e.g. ``from ai import risk``)
so this package has no import side effects.
"""

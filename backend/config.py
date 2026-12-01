"""Application configuration loaded from environment variables.

All values come from the backend `.env` file (see `.env.example`).
Keeping configuration in one place means budget/role limits and scoring
rules can be tuned without touching business logic.
"""

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Runtime settings for the backend."""

    # --- Supabase ---
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")

    # --- Auth ---
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-change-me")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")
    )

    # --- CORS ---
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ]

    # --- Fantasy team rules (project-defined, configurable) ---
    FANTASY_BUDGET: float = float(os.getenv("FANTASY_BUDGET", "100"))
    TEAM_SIZE: int = int(os.getenv("TEAM_SIZE", "11"))
    ROLE_LIMITS: dict[str, tuple[int, int]] = {
        "Wicket-Keeper": (1, 4),
        "Batsman": (3, 5),
        "All-Rounder": (1, 4),
        "Bowler": (3, 5),
    }

    # --- Fantasy scoring (project-defined, configurable) ---
    POINTS_PER_RUN: int = 1
    POINTS_PER_FOUR: int = 1
    POINTS_PER_SIX: int = 2
    POINTS_PER_WICKET: int = 20
    POINTS_PER_CATCH: int = 10
    CAPTAIN_MULTIPLIER: float = 2.0
    VICE_CAPTAIN_MULTIPLIER: float = 1.5

    # --- AI scoring weights (project-defined, configurable) ---
    AI_WEIGHT_PREDICTED_POINTS: float = 0.40
    AI_WEIGHT_RECENT_FORM: float = 0.25
    AI_WEIGHT_CONSISTENCY: float = 0.20
    AI_WEIGHT_VALUE: float = 0.15


settings = Settings()

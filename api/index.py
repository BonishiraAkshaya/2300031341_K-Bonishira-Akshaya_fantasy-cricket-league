"""Vercel ASGI entry point (Vercel Python runtime).

Vercel's Python runtime loads the top-level ``app`` object from this file and
serves it as a single serverless function. This module is a thin shim only:

* it puts the existing ``backend/`` directory on the import path so the
  application's top-level modules (``config``, ``routes``, ``services``,
  ``dao``, ``ai`` ...) resolve exactly as they do when uvicorn runs from
  ``backend/``;
* it re-exports the FastAPI ``app`` that already exists in ``backend/main.py``.

No second FastAPI application is created here and ``backend/main.py`` is left
completely untouched, so every existing route (``/``, ``/api/health``,
``/api/auth/...``, ``/api/players/...``, ``/api/matches/...``,
``/api/teams/...``, ``/api/points/...``, ``/api/ai/...``, ``/api/config/...``,
``/api/users/...``) stays identical.
"""

import os
import sys

# Make the existing backend package importable.
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))

# Re-export the existing FastAPI app for Vercel.
from main import app  # noqa: E402  (imported after sys.path is configured)

__all__ = ["app"]

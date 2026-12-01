"""FastAPI dependencies for authentication.

``get_current_user`` is the single helper protected routes depend on. It reads
the ``Authorization: Bearer <token>`` header, verifies the JWT and loads the
authenticated user (safe columns only) from the database.
"""

from __future__ import annotations

from typing import Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from auth.security import decode_access_token
from dao import UserDAO
from exceptions import AuthenticationError

# auto_error=False so a missing header produces our own 401 response instead of
# FastAPI's default 403.
_bearer_scheme = HTTPBearer(auto_error=False)

_user_dao = UserDAO()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict[str, Any]:
    """Return the authenticated user's safe record or raise 401."""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("authentication required")

    payload = decode_access_token(credentials.credentials)

    subject = payload.get("sub")
    if subject is None:
        raise AuthenticationError("invalid token payload")

    try:
        user_id = int(subject)
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("invalid token subject") from exc

    user = _user_dao.get_user_by_id(user_id)
    if user is None:
        raise AuthenticationError("user no longer exists")
    return user

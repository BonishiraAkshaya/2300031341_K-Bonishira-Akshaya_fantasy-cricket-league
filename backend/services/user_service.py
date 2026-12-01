"""User-related business logic (safe reads + creation)."""

from __future__ import annotations

from typing import Any

from dao import UserDAO
from exceptions import UserNotFoundError
from services.auth_service import AuthService


class UserService:
    """Coordinates user creation and safe user retrieval via ``UserDAO``."""

    def __init__(
        self,
        user_dao: UserDAO | None = None,
        auth_service: AuthService | None = None,
    ) -> None:
        self._users = user_dao or UserDAO()
        # Registration (hashing + uniqueness) is owned by AuthService; reuse it
        # instead of duplicating the password logic here.
        self._auth = auth_service or AuthService(self._users)

    def list_users(self) -> list[dict[str, Any]]:
        """Return every user (password hashes are never included)."""
        return self._users.get_all_users()

    def get_user(self, user_id: int) -> dict[str, Any]:
        """Return a single user or raise ``UserNotFoundError``."""
        user = self._users.get_user_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"user {user_id} not found")
        return user

    def create_user(
        self,
        name: str,
        email: str,
        password: str,
        user_type: str = "USER",
    ) -> dict[str, Any]:
        """Create a user with a hashed password (delegates to ``AuthService``)."""
        return self._auth.register(name, email, password, user_type)

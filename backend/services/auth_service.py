"""Authentication/service-layer logic (registration + login)."""

from __future__ import annotations

from typing import Any

from auth.security import create_access_token, hash_password, verify_password
from dao import DatabaseError, UserDAO
from exceptions import AuthenticationError, EmailAlreadyRegisteredError


class AuthService:
    """Handles user registration and credential verification.

    Passwords are hashed here (never in the DAO or routes) and the password
    hash never leaves this layer.
    """

    def __init__(self, user_dao: UserDAO | None = None) -> None:
        self._users = user_dao or UserDAO()

    def register(
        self,
        name: str,
        email: str,
        password: str,
        user_type: str = "USER",
    ) -> dict[str, Any]:
        """Create a new user with a hashed password and return safe data."""
        if self._users.get_user_by_email(email) is not None:
            raise EmailAlreadyRegisteredError("email is already registered")

        password_hash = hash_password(password)
        user = self._users.create_user(name, email, password_hash, user_type)
        if user is None:
            raise DatabaseError("could not create user")
        return user

    def authenticate(self, email: str, password: str) -> tuple[str, dict[str, Any]]:
        """Verify credentials and return ``(access_token, safe_user)``.

        A missing user and a wrong password produce the same error so the
        endpoint does not reveal whether an email is registered.
        """
        row = self._users.get_user_by_email(email)
        if row is None or not verify_password(password, row.get("password_hash", "")):
            raise AuthenticationError("invalid email or password")

        user = {key: value for key, value in row.items() if key != "password_hash"}
        token = create_access_token(
            user["user_id"],
            {"email": user["email"], "user_type": user["user_type"]},
        )
        return token, user

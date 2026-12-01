"""User data access (``users`` table).

Only database operations live here. Authentication, password hashing and any
business rules belong to the Service Layer (Phase 4). The password hash is
never returned by the general read methods; ``get_user_by_email`` returns the
full row because the login service will need the hash to verify credentials.
"""

from typing import Any

from dao.base import BaseDAO, handle_db_errors

# Columns that are safe to return (never expose the password hash).
_SAFE_COLUMNS = "user_id, name, email, user_type, created_at"


def _without_password(row: dict[str, Any] | None) -> dict[str, Any] | None:
    """Return a copy of ``row`` with the password hash removed."""
    if row is None:
        return None
    return {key: value for key, value in row.items() if key != "password_hash"}


class UserDAO(BaseDAO):
    """CRUD operations for the ``users`` table."""

    TABLE = "users"

    def create_user(
        self,
        name: str,
        email: str,
        password_hash: str,
        user_type: str = "USER",
    ) -> dict[str, Any] | None:
        """Insert a new user and return it (without the password hash)."""
        payload = {
            "name": name,
            "email": email,
            "password_hash": password_hash,
            "user_type": user_type,
        }
        with handle_db_errors():
            response = self.client.table(self.TABLE).insert(payload).execute()
        return _without_password(self._row(response))

    def get_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        """Return a single user by primary key, or ``None`` if missing."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select(_SAFE_COLUMNS)
                .eq("user_id", user_id)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        """Return the full user row (including ``password_hash``) by email.

        The password hash is included on purpose: the Service Layer will need it
        to verify a login. It must never be exposed through an API response.
        """
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select("*")
                .eq("email", email)
                .maybe_single()
                .execute()
            )
        return self._maybe_row(response)

    def get_all_users(self) -> list[dict[str, Any]]:
        """Return every user (without password hashes)."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .select(_SAFE_COLUMNS)
                .order("user_id")
                .execute()
            )
        return response.data or []

    def update_user(self, user_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Apply ``updates`` to a user and return the updated row (no hash)."""
        if not updates:
            return self.get_user_by_id(user_id)
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .update(updates)
                .eq("user_id", user_id)
                .execute()
            )
        return _without_password(self._row(response))

    def delete_user(self, user_id: int) -> bool:
        """Delete a user. Returns ``True`` if a row was removed."""
        with handle_db_errors():
            response = (
                self.client.table(self.TABLE)
                .delete()
                .eq("user_id", user_id)
                .execute()
            )
        return bool(response.data)

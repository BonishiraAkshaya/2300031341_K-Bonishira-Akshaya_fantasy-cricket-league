"""Shared helpers for the DAO layer.

Every DAO subclasses :class:`BaseDAO`, which exposes the one shared Supabase
client (from ``database.supabase``) plus a small error-translation helper.
Keeping this in a single place means each DAO module contains only the
table-specific queries it needs.
"""

from contextlib import contextmanager
from typing import Any, Iterator

import httpx
from postgrest.exceptions import APIError
from supabase import Client

from dao.exceptions import (
    ConstraintViolationError,
    DatabaseConnectionError,
    DatabaseError,
    DuplicateRecordError,
    ForeignKeyViolationError,
)
from database.supabase import get_supabase

# PostgreSQL SQLSTATE codes we translate into specific DAO exceptions.
_UNIQUE_VIOLATION = "23505"
_FOREIGN_KEY_VIOLATION = "23503"
_CHECK_VIOLATION = "23514"
_NOT_NULL_VIOLATION = "23502"


def _translate_api_error(exc: APIError) -> DatabaseError:
    """Map a PostgREST/PostgreSQL error to the matching DAO exception."""
    code = exc.code or ""
    message = exc.message or "database request failed"

    if code == _UNIQUE_VIOLATION:
        return DuplicateRecordError(message)
    if code == _FOREIGN_KEY_VIOLATION:
        return ForeignKeyViolationError(message)
    if code in (_CHECK_VIOLATION, _NOT_NULL_VIOLATION):
        return ConstraintViolationError(message)
    return DatabaseError(message)


@contextmanager
def handle_db_errors() -> Iterator[None]:
    """Translate Supabase/transport errors into DAO exceptions.

    Wrap each Supabase call in this context manager so individual DAO methods
    stay short and readable::

        with handle_db_errors():
            response = self.client.table("players").select("*").execute()
    """
    try:
        yield
    except APIError as exc:
        raise _translate_api_error(exc) from exc
    except httpx.HTTPError as exc:
        raise DatabaseConnectionError("could not reach Supabase") from exc


class BaseDAO:
    """Base class providing the shared Supabase client and small helpers."""

    @property
    def client(self) -> Client:
        """The cached Supabase client (the single database connection layer)."""
        return get_supabase()

    @staticmethod
    def _row(response: Any) -> dict[str, Any] | None:
        """Return the first row of a response list, or ``None`` if empty."""
        data = getattr(response, "data", None)
        if not data:
            return None
        return data[0]

    @staticmethod
    def _maybe_row(response: Any) -> dict[str, Any] | None:
        """Return the row of a ``maybe_single()`` response, or ``None``."""
        if response is None:
            return None
        return response.data

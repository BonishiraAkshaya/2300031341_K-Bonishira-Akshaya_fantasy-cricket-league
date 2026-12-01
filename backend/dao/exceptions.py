"""DAO-level exceptions.

The DAO layer translates Supabase/PostgREST failures into these small,
storage-agnostic exceptions so the Service Layer (Phase 4) can react to them
without knowing anything about PostgREST error codes or HTTP. Mapping these to
HTTP status codes is the route layer's job, not the DAO's.
"""


class DAOError(Exception):
    """Base class for every error raised by the DAO layer."""


class DatabaseConnectionError(DAOError):
    """The database could not be reached (network/transport failure)."""


class DatabaseError(DAOError):
    """A database/API error that has no more specific DAO exception."""


class RecordNotFoundError(DAOError):
    """A requested record does not exist."""


class DuplicateRecordError(DAOError):
    """A UNIQUE constraint was violated (e.g. duplicate email)."""


class ForeignKeyViolationError(DAOError):
    """A referenced record does not exist (foreign key violated)."""


class ConstraintViolationError(DAOError):
    """A CHECK / NOT NULL constraint was violated by the submitted data."""

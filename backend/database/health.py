"""Database connectivity helper used by the API health endpoint.

The application must stay "healthy" even when the database is not configured
or temporarily unreachable, so this returns a status string instead of raising.
The concrete status is reported separately from the overall application status.
"""

from config import settings
from database.supabase import get_supabase

# Reuse a single lightweight probe query against a known table.
_PROBE_TABLE = "players"


def check_database() -> str:
    """Return a short, secret-free description of database connectivity.

    Possible values:
        "connected"      -- Supabase reachable and the schema responds
        "not_configured" -- SUPABASE_URL / SUPABASE_KEY missing
        "error:<Type>"   -- connection or query failed (no details leaked)
    """
    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        return "not_configured"

    try:
        client = get_supabase()
        client.table(_PROBE_TABLE).select("player_id").limit(1).execute()
        return "connected"
    except Exception as exc:  # noqa: BLE001 - report only the error type
        return f"error:{type(exc).__name__}"


def database_is_configured() -> bool:
    """Whether Supabase credentials are present."""
    return bool(settings.SUPABASE_URL and settings.SUPABASE_KEY)

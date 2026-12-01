"""Supabase client factory.

The DAO layer is the only place that talks to Supabase, and it gets its
client from here. The client is created lazily so the app can still start
(and serve /docs) before credentials are configured.
"""

from supabase import Client, create_client

from config import settings

_client: Client | None = None


def get_supabase() -> Client:
    """Return a cached Supabase client, creating it on first use."""
    global _client
    if _client is None:
        if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
            raise RuntimeError(
                "SUPABASE_URL and SUPABASE_KEY must be set in backend/.env"
            )
        _client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
    return _client

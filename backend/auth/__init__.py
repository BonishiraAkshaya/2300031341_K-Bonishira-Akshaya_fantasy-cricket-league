"""Authentication utilities (password hashing + JWT).

Kept separate from the DAO layer on purpose: the DAO only talks to the
database, while hashing and token handling are pure application concerns.
"""

from auth.dependencies import get_current_user
from auth.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

__all__ = [
    "hash_password",
    "verify_password",
    "create_access_token",
    "decode_access_token",
    "get_current_user",
]

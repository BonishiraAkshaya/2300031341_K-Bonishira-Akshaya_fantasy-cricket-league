"""Password hashing and JWT creation/verification.

Passwords are hashed with bcrypt (via passlib) and never stored or logged in
plain text. JSON Web Tokens are signed with the application ``SECRET_KEY``
read from ``backend/.env`` -- the secret is never hardcoded here.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from config import settings
from exceptions import AuthenticationError

# bcrypt is the hashing scheme; ``deprecated="auto"`` lets passlib upgrade
# hashes automatically if the scheme ever changes.
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Return a salted bcrypt hash for ``password``."""
    return _pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Return ``True`` if ``plain_password`` matches ``password_hash``.

    A malformed/unknown stored hash is treated as a failed verification rather
    than an error, so a corrupt record cannot be used to probe the system.
    """
    try:
        return _pwd_context.verify(plain_password, password_hash)
    except (ValueError, TypeError):
        return False


def create_access_token(
    subject: int | str,
    extra_claims: dict[str, Any] | None = None,
    expires_minutes: int | None = None,
) -> str:
    """Create a signed JWT for ``subject`` (the user id).

    The token always contains the user id (``sub``), an issue time and an
    expiration. ``extra_claims`` can add useful identity information
    (e.g. email, user_type).
    """
    now = datetime.now(timezone.utc)
    minutes = expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    claims: dict[str, Any] = {
        "sub": str(subject),
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    if extra_claims:
        claims.update(extra_claims)
    return jwt.encode(claims, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and verify a JWT, returning its claims.

    Raises :class:`AuthenticationError` if the token is invalid, tampered with
    or expired (including signature/expiration failures).
    """
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as exc:
        raise AuthenticationError("invalid or expired token") from exc

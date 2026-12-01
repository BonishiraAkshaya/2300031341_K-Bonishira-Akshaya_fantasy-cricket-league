"""Authentication routes (thin HTTP layer -> AuthService).

The route only validates the request shape and delegates all credential work
(hashing, verification, token creation) to ``AuthService``.
"""

from typing import Any

from fastapi import APIRouter, Depends

from auth import get_current_user
from schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from schemas.user import UserResponse
from services import AuthService

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

_auth = AuthService()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    summary="Register a new user",
)
def register(payload: RegisterRequest) -> dict[str, Any]:
    """Create a user with a hashed password; the plain password is never stored."""
    return _auth.register(payload.name, payload.email, payload.password)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in and receive a JWT access token",
)
def login(payload: LoginRequest) -> dict[str, Any]:
    """Verify credentials and return a signed access token plus safe user info."""
    token, user = _auth.authenticate(payload.email, payload.password)
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the current authenticated user",
)
def read_me(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    """Return the safe profile of the user identified by the bearer token."""
    return current_user

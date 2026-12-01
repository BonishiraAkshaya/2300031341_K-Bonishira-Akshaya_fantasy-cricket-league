"""User routes (thin HTTP layer -> UserService -> UserDAO)."""

from typing import Any

from fastapi import APIRouter

from schemas.user import UserResponse
from services import UserService

router = APIRouter(prefix="/api/users", tags=["Users"])

_users = UserService()


@router.get("", response_model=list[UserResponse], summary="List users")
def list_users() -> list[dict[str, Any]]:
    """Return every user (password hashes are never returned)."""
    return _users.list_users()


@router.get("/{user_id}", response_model=UserResponse, summary="Get a user")
def get_user(user_id: int) -> dict[str, Any]:
    """Return a single user by id, or 404 if it does not exist."""
    return _users.get_user(user_id)

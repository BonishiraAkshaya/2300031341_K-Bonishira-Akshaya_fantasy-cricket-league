"""User routes (thin HTTP layer).

Phase 3 scaffold: these endpoints call the DAO directly so the data-access
layer can be exercised. The Service Layer (Phase 4) will be inserted between
the routes and the DAOs.
"""

from fastapi import APIRouter

from dao.exceptions import RecordNotFoundError
from dao.user_dao import UserDAO
from schemas.user import UserResponse

router = APIRouter(prefix="/api/users", tags=["Users"])

_user_dao = UserDAO()


@router.get("", response_model=list[UserResponse], summary="List users")
def list_users() -> list[dict]:
    """Return every user (password hashes are never returned)."""
    return _user_dao.get_all_users()


@router.get("/{user_id}", response_model=UserResponse, summary="Get a user")
def get_user(user_id: int) -> dict:
    """Return a single user by id, or 404 if it does not exist."""
    user = _user_dao.get_user_by_id(user_id)
    if user is None:
        raise RecordNotFoundError(f"user {user_id} not found")
    return user

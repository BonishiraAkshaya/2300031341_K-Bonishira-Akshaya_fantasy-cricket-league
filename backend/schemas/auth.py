"""Authentication request/response schemas."""

from pydantic import BaseModel, Field

from schemas.user import UserResponse

# Simple e-mail shape check mirroring the database's users_email_format constraint.
_EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterRequest(BaseModel):
    """Payload for registering a new user (plain password; hashed by the service)."""

    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., pattern=_EMAIL_PATTERN)
    password: str = Field(..., min_length=6)


class LoginRequest(BaseModel):
    """Login credentials."""

    email: str = Field(..., pattern=_EMAIL_PATTERN)
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    """JWT access token plus the authenticated user's safe information."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse

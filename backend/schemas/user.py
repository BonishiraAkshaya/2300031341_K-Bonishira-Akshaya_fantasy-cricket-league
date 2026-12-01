"""User request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# Simple e-mail shape check mirroring the database's users_email_format constraint.
_EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class UserCreate(BaseModel):
    """Payload for creating a user (plain password; hashed by the Service Layer)."""

    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., pattern=_EMAIL_PATTERN)
    password: str = Field(..., min_length=6)
    user_type: str = Field(default="USER", pattern="^(USER|ADMIN)$")


class UserResponse(BaseModel):
    """User data returned to clients (never includes the password hash)."""

    model_config = ConfigDict(from_attributes=True)

    user_id: int
    name: str
    email: str
    user_type: str
    created_at: datetime

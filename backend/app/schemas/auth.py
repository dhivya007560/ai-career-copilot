"""Pydantic schemas for authentication and user profile endpoints."""

from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    """Registration payload accepting either full_name or name."""

    full_name: str = Field(
        ...,
        min_length=2,
        max_length=120,
        validation_alias=AliasChoices("full_name", "name"),
    )
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)


class UserLoginRequest(BaseModel):
    """Login payload."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=72)


class UserProfileUpdate(BaseModel):
    """Profile update payload."""

    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    target_role: str | None = Field(default=None, max_length=120)
    education_summary: str | None = Field(default=None, max_length=2000)
    experience_years: float | None = Field(default=None, ge=0.0, le=50.0)


class UserResponse(BaseModel):
    """Public user representation (never includes password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    target_role: str | None = None
    education_summary: str | None = None
    experience_years: float = 0.0
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT authentication response."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def _normalize_email(cls, value):
        # phones add spaces/capitals: " Maria@Email.com " must be the same account as "maria@email.com"
        return value.strip().lower() if isinstance(value, str) else value


class SignupRequest(LoginRequest):
    name: str = Field(default="", max_length=80)
    invite_code: str = Field(min_length=4, max_length=128)
    accepted_privacy: bool = False


class ChangePasswordRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)
    current_password: str | None = Field(default=None, max_length=128)


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    name: str
    created_at: datetime
    role: Literal["user", "admin"] = "user"
    share_analyses_with_admin: bool = False
    must_change_password: bool = False


class UserSettings(BaseModel):
    share_analyses_with_admin: bool = False


class AuthResponse(BaseModel):
    user: UserPublic


class SessionStatus(BaseModel):
    authenticated: bool
    user: UserPublic | None = None
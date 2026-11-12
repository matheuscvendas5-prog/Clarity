from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class SignupRequest(LoginRequest):
    name: str = Field(default="", max_length=80)
    invite_code: str = Field(min_length=4, max_length=128)


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    name: str
    created_at: datetime
    role: Literal["user", "admin"] = "user"
    share_analyses_with_admin: bool = False


class UserSettings(BaseModel):
    share_analyses_with_admin: bool = False


class AuthResponse(BaseModel):
    user: UserPublic


class SessionStatus(BaseModel):
    authenticated: bool
    user: UserPublic | None = None
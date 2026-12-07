from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints

FirstName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=80),
]


class UserCreate(BaseModel):
    first_name: FirstName
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UserProfileUpdate(BaseModel):
    first_name: FirstName


class NotificationPreferencesUpdate(BaseModel):
    email_notifications_enabled: bool
    browser_notifications_enabled: bool


class NotificationPreferencesResponse(BaseModel):
    email_notifications_enabled: bool
    browser_notifications_enabled: bool
    browser_push_supported: bool
    vapid_public_key: str | None = None

    model_config = {"from_attributes": True}


class PushSubscriptionRequest(BaseModel):
    endpoint: str = Field(min_length=1, max_length=2048)
    keys: dict[str, str]


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class PasswordResetResponse(BaseModel):
    message: str


class UserResponse(BaseModel):
    id: int
    first_name: str | None = None
    email: EmailStr
    avatar_url: str | None = None
    role: Literal["user", "admin"]
    is_active: bool

    model_config = {"from_attributes": True}
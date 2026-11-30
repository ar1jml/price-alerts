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


class UserResponse(BaseModel):
    id: int
    first_name: str | None = None
    email: EmailStr
    avatar_url: str | None = None

    model_config = {"from_attributes": True}
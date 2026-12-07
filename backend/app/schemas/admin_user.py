from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

AdminRole = Literal["user", "admin"]
AdminFirstName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=80),
]


class AdminUserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: AdminFirstName
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: AdminRole = "user"
    is_active: bool = True


class AdminUserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: AdminFirstName | None = None
    email: EmailStr | None = None
    role: AdminRole | None = None
    is_active: bool | None = None

    def changes(self) -> dict:
        changes = self.model_dump(exclude_unset=True)
        if not changes:
            raise ValueError("At least one user field must be provided.")
        if any(value is None for value in changes.values()):
            raise ValueError("User fields cannot be null.")
        return changes

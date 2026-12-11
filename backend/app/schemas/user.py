
import re
from typing import Literal

from pydantic import (
    BaseModel,
    EmailStr,
    ConfigDict,
    Field,
    field_validator
)


UserRole = Literal["viewer", "analyst", "admin"]


class UserCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    username: str = Field(
        min_length=3,
        max_length=50
    )

    email: EmailStr

    password: str = Field(
        min_length=10,
        max_length=1024
    )

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:

        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", value):
            raise ValueError(
                "Username may contain letters, numbers, "
                "underscores, dots and hyphens only."
            )

        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:

        if value.isspace():
            raise ValueError("Password cannot contain only spaces.")

        if not any(char.isalpha() for char in value):
            raise ValueError("Password must contain a letter.")

        if not any(char.isdigit() for char in value):
            raise ValueError("Password must contain a number.")

        return value


class UserResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    username: str
    email: EmailStr
    role: UserRole
    is_active: bool


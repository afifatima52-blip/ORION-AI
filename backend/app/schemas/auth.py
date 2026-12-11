
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class LoginRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    username: str = Field(
        min_length=1,
        max_length=50
    )

    password: str = Field(
        min_length=1,
        max_length=1024
    )

    @field_validator("username")
    @classmethod
    def clean_username(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Username cannot be empty.")

        return value


class TokenResponse(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    access_token: str = Field(
        min_length=1,
        max_length=8192
    )

    token_type: Literal["bearer"] = "bearer"




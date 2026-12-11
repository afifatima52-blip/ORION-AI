
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / "backend" / "config" / "settings.env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "ORION AI"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = (
        "Intelligent Enterprise Data Science & AI Platform"
    )

    DEBUG: bool = False

    SECRET_KEY: str = Field(min_length=32)

    ALGORITHM: Literal["HS256"] = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        ge=5,
        le=1440
    )

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:

        value = value.strip()

        weak_keys = {
            "your-secret-key",
            "change-me",
            "secret",
            "password"
        }

        if len(value) < 32 or value.lower() in weak_keys:
            raise ValueError(
                "SECRET_KEY must contain at least 32 characters "
                "and must not be a default placeholder."
            )

        return value


settings = Settings()

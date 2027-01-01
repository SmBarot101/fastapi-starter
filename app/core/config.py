"""Typed settings, read from environment variables or a local .env file."""

from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["local", "test", "staging", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class Settings(BaseSettings):
    """All configuration in one place.

    Each field is filled from the environment variable with the same name in
    upper case, so `app_name` comes from APP_NAME. A bad value stops the app at
    startup with a clear message.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        # A .env file may hold variables meant for other tools.
        extra="ignore",
        # Settings never change while the app is running.
        frozen=True,
    )

    app_name: str = "fastapi-starter"
    environment: Environment = "local"
    log_level: LogLevel = "INFO"
    # Websites that may call this API from a browser. Empty means none.
    cors_origins: list[str] = []

    @field_validator("cors_origins")
    @classmethod
    def reject_wildcard(cls, origins: list[str]) -> list[str]:
        if "*" in origins:
            raise ValueError('list each origin by name instead of using "*"')
        return origins

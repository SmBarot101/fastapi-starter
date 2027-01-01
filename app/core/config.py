"""Typed settings, read from environment variables or a local .env file."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["local", "test", "staging", "production"]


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

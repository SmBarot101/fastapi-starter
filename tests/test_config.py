"""Settings loading. See `clean_environment` in conftest.py for the setup."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app


def test_defaults_work_without_any_configuration() -> None:
    settings = Settings()

    assert settings.app_name == "fastapi-starter"
    assert settings.environment == "local"
    assert settings.log_level == "INFO"
    assert settings.cors_origins == []


def test_values_come_from_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_NAME", "orders-api")
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("CORS_ORIGINS", '["http://localhost:5173"]')

    settings = Settings()

    assert settings.app_name == "orders-api"
    assert settings.environment == "production"
    assert settings.cors_origins == ["http://localhost:5173"]


def test_values_come_from_env_file(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("ENVIRONMENT=staging\nOTHER_TOOL=ignored\n")

    assert Settings().environment == "staging"


def test_environment_variable_wins_over_env_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".env").write_text("ENVIRONMENT=staging\n")
    monkeypatch.setenv("ENVIRONMENT", "production")

    assert Settings().environment == "production"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("ENVIRONMENT", "prod"),
        ("LOG_LEVEL", "LOUD"),
        ("CORS_ORIGINS", '["*"]'),
    ],
)
def test_bad_values_are_rejected(
    name: str, value: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError, match=name.lower()):
        Settings()


def test_create_app_loads_settings_when_none_are_passed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ENVIRONMENT", "staging")

    with TestClient(create_app()) as client:
        assert client.get("/health").json()["environment"] == "staging"

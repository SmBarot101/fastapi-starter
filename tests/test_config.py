"""Settings loading.

Every test here runs in an empty temporary folder with the app's variables
unset, so your own .env file and shell cannot change the result.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app


@pytest.fixture(autouse=True)
def clean_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    for field_name in Settings.model_fields:
        monkeypatch.delenv(field_name.upper(), raising=False)


def test_defaults_work_without_any_configuration() -> None:
    settings = Settings()

    assert settings.app_name == "fastapi-starter"
    assert settings.environment == "local"


def test_values_come_from_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_NAME", "orders-api")
    monkeypatch.setenv("ENVIRONMENT", "production")

    settings = Settings()

    assert settings.app_name == "orders-api"
    assert settings.environment == "production"


def test_values_come_from_env_file(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("ENVIRONMENT=staging\nOTHER_TOOL=ignored\n")

    assert Settings().environment == "staging"


def test_environment_variable_wins_over_env_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".env").write_text("ENVIRONMENT=staging\n")
    monkeypatch.setenv("ENVIRONMENT", "production")

    assert Settings().environment == "production"


def test_unknown_environment_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "prod")

    with pytest.raises(ValidationError, match="environment"):
        Settings()


def test_create_app_loads_settings_when_none_are_passed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ENVIRONMENT", "staging")

    with TestClient(create_app()) as client:
        assert client.get("/health").json()["environment"] == "staging"

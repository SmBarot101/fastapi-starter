"""Fixtures shared by all tests."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    """Fixed settings. `_env_file=None` ignores any local .env file."""
    return Settings(_env_file=None, app_name="test-app", environment="test")


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    """A new app for every test, so tests cannot affect each other."""
    return create_app(settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client

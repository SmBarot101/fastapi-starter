from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import __version__


def test_health_reports_status_version_and_environment(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": __version__,
        "environment": "test",
    }


def test_app_uses_the_name_from_settings(app: FastAPI) -> None:
    assert app.title == "test-app"

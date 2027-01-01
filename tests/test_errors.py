"""Every kind of error must use the same JSON shape."""

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response

from app.core.errors import ConflictError, NotFoundError


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    """A client for an app with extra routes that fail in different ways."""

    @app.get("/missing")
    async def missing() -> None:
        raise NotFoundError("thing_not_found", "There is no such thing.")

    @app.get("/conflict")
    async def conflict() -> None:
        raise ConflictError("thing_exists", "That thing already exists.")

    @app.get("/number")
    async def number(value: int) -> int:
        return value

    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("db password is hunter2")

    # By default the test client re-raises server errors. We want to see the
    # response that a real client would get.
    return TestClient(app, raise_server_exceptions=False)


def read_error(response: Response) -> dict[str, Any]:
    """Check the parts that all errors share, then return the error."""
    body = response.json()
    assert list(body) == ["error"]
    error: dict[str, Any] = body["error"]
    assert list(error) == ["code", "message", "details", "request_id"]
    assert error["request_id"] == response.headers["X-Request-ID"]
    return error


@pytest.mark.parametrize(
    ("path", "status", "code", "message"),
    [
        ("/missing", 404, "thing_not_found", "There is no such thing."),
        ("/conflict", 409, "thing_exists", "That thing already exists."),
    ],
)
def test_app_errors(
    client: TestClient, path: str, status: int, code: str, message: str
) -> None:
    response = client.get(path)

    assert response.status_code == status
    error = read_error(response)
    assert error["code"] == code
    assert error["message"] == message
    assert error["details"] is None


def test_validation_error_names_the_field_but_hides_the_input(
    client: TestClient,
) -> None:
    response = client.get("/number", params={"value": "my-secret"})

    assert response.status_code == 422
    error = read_error(response)
    assert error["code"] == "validation_error"
    assert [detail["field"] for detail in error["details"]] == ["query.value"]
    assert "my-secret" not in response.text


def test_unknown_route(client: TestClient) -> None:
    response = client.get("/nope")

    assert response.status_code == 404
    assert read_error(response)["code"] == "not_found"


def test_wrong_method_keeps_the_allow_header(client: TestClient) -> None:
    response = client.post("/health")

    assert response.status_code == 405
    assert read_error(response)["code"] == "method_not_allowed"
    assert "GET" in response.headers["Allow"]


def test_unexpected_error_hides_internals_and_logs_the_traceback(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    response = client.get("/crash", headers={"X-Request-ID": "trace-me"})

    assert response.status_code == 500
    error = read_error(response)
    assert error["code"] == "internal_error"
    assert error["request_id"] == "trace-me"
    assert "hunter2" not in response.text
    assert "RuntimeError" not in response.text

    assert "unexpected error request_id=trace-me" in caplog.text
    assert "Traceback" in caplog.text
    assert "RuntimeError: db password is hunter2" in caplog.text

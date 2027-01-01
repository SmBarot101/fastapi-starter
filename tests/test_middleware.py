"""Request IDs, the request log line and CORS."""

import logging
import re
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

ORIGIN = "http://localhost:5173"


@pytest.fixture
def cors_client() -> TestClient:
    return TestClient(create_app(Settings(cors_origins=[ORIGIN])))


def request_lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.name == "app.core.middleware"
    ]


def test_new_request_id_for_every_request(client: TestClient) -> None:
    first = client.get("/health").headers["X-Request-ID"]
    second = client.get("/health").headers["X-Request-ID"]

    assert UUID(first) != UUID(second)


@pytest.mark.parametrize("request_id", ["abc-123", "A.b_c", "x" * 64])
def test_safe_request_id_is_kept(client: TestClient, request_id: str) -> None:
    response = client.get("/health", headers={"X-Request-ID": request_id})

    assert response.headers["X-Request-ID"] == request_id


@pytest.mark.parametrize(
    "request_id", ["", "x" * 65, "has space", "a;b", "<script>", "line\n"]
)
def test_unsafe_request_id_is_replaced(client: TestClient, request_id: str) -> None:
    response = client.get("/health", headers={"X-Request-ID": request_id})

    assert UUID(response.headers["X-Request-ID"])


def test_one_log_line_per_request(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    client.get("/health", headers={"X-Request-ID": "abc-123"})

    [line] = request_lines(caplog)
    assert re.fullmatch(
        r"method=GET path=/health status=200 duration_ms=\d+\.\d request_id=abc-123",
        line,
    )


def test_private_data_is_not_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    client.post(
        "/nope",
        params={"token": "secret-query"},
        headers={"Authorization": "Bearer secret-header"},
        json={"password": "secret-body"},
    )

    assert "path=/nope " in request_lines(caplog)[0]
    assert "secret" not in caplog.text


def test_crafted_path_cannot_fake_a_log_line(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    client.get("/x%0Amethod=GET%1B[31m")

    [line] = request_lines(caplog)
    assert line.isprintable()


def test_log_level_comes_from_settings(caplog: pytest.LogCaptureFixture) -> None:
    TestClient(create_app(Settings(log_level="WARNING"))).get("/health")

    assert request_lines(caplog) == []


def test_server_access_log_is_off(client: TestClient) -> None:
    client.get("/health")

    assert not logging.getLogger("uvicorn.access").isEnabledFor(logging.INFO)


def test_cors_is_off_by_default(client: TestClient) -> None:
    response = client.get("/health", headers={"Origin": ORIGIN})

    assert "Access-Control-Allow-Origin" not in response.headers


def test_cors_allows_only_listed_origins(cors_client: TestClient) -> None:
    allowed = cors_client.get("/health", headers={"Origin": ORIGIN})
    other = cors_client.get("/health", headers={"Origin": "http://evil.example"})

    assert allowed.headers["Access-Control-Allow-Origin"] == ORIGIN
    assert "Access-Control-Allow-Origin" not in other.headers


def test_cors_preflight_gets_a_request_id(cors_client: TestClient) -> None:
    response = cors_client.options(
        "/health",
        headers={"Origin": ORIGIN, "Access-Control-Request-Method": "GET"},
    )

    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == ORIGIN
    assert UUID(response.headers["X-Request-ID"])

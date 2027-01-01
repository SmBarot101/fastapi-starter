"""Gives every request an ID, and logs one line when it is finished."""

import logging
import re
import time
from collections.abc import Awaitable, Callable
from urllib.parse import quote
from uuid import uuid4

from fastapi import Request, Response

REQUEST_ID_HEADER = "X-Request-ID"
SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")

logger = logging.getLogger(__name__)


def choose_request_id(incoming: str | None) -> str:
    """Keep the caller's ID if it is safe to log, otherwise make a new one."""
    if incoming and SAFE_REQUEST_ID.fullmatch(incoming):
        return incoming
    return str(uuid4())


async def request_context(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    request_id = choose_request_id(request.headers.get(REQUEST_ID_HEADER))
    request.state.request_id = request_id

    status = 500  # Stays 500 if the code below raises.
    start = time.perf_counter()
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers[REQUEST_ID_HEADER] = request_id
        return response
    finally:
        logger.info(
            "method=%s path=%s status=%d duration_ms=%.1f request_id=%s",
            request.method,
            # Escape the path so that a crafted URL cannot fake a log line.
            quote(request.scope["path"]),
            status,
            (time.perf_counter() - start) * 1000,
            request_id,
        )

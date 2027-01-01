"""App exceptions, and the handlers that turn every error into one JSON shape."""

import logging
from collections.abc import Mapping
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.middleware import REQUEST_ID_HEADER
from app.schemas.common import ErrorDetail, ErrorResponse, FieldError

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base class for expected errors. The client sees the code and message."""

    status_code = HTTPStatus.BAD_REQUEST

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class NotFoundError(AppError):
    status_code = HTTPStatus.NOT_FOUND


class ConflictError(AppError):
    status_code = HTTPStatus.CONFLICT


def error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: list[FieldError] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            details=details,
            request_id=request.state.request_id,
        )
    )
    return JSONResponse(body.model_dump(), status_code=status_code, headers=headers)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_response(request, exc.status_code, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Pydantic also reports the rejected input. Leave it out, because it
        # could be a password or other private data.
        details = [
            FieldError(
                field=".".join(str(part) for part in error["loc"]),
                message=error["msg"],
            )
            for error in exc.errors()
        ]
        return error_response(
            request,
            HTTPStatus.UNPROCESSABLE_ENTITY,
            "validation_error",
            "The request is not valid.",
            details,
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
        # Raised by the framework, for example for unknown routes (404) and
        # wrong methods (405). "Not Found" becomes the code "not_found".
        code = HTTPStatus(exc.status_code).phrase.lower().replace(" ", "_")
        return error_response(
            request, exc.status_code, code, exc.detail, headers=exc.headers
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        request_id = request.state.request_id
        logger.error("unexpected error request_id=%s", request_id, exc_info=exc)
        return error_response(
            request,
            HTTPStatus.INTERNAL_SERVER_ERROR,
            "internal_error",
            "Something went wrong on our side.",
            # This handler runs outside our middleware, so the middleware
            # cannot add the header here.
            headers={REQUEST_ID_HEADER: request_id},
        )

"""Response models shared by the whole API."""

from pydantic import BaseModel


class Page[T](BaseModel):
    """One page of a list. `total` counts all matches, not just this page."""

    items: list[T]
    total: int
    limit: int
    offset: int


class FieldError(BaseModel):
    """One problem in the request, such as `body.price`."""

    field: str
    message: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[FieldError] | None
    request_id: str


class ErrorResponse(BaseModel):
    """The one shape used for every error."""

    error: ErrorDetail

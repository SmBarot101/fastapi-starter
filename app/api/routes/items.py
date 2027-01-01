"""Item endpoints. They only translate between HTTP and the service."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response, status

from app.api.deps import ItemServiceDep
from app.schemas.common import ErrorResponse, Page
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate

# The `responses` arguments only describe the errors in the API docs.
router = APIRouter(
    prefix="/items",
    tags=["items"],
    responses={422: {"model": ErrorResponse, "description": "Invalid request"}},
)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Name already taken"}},
)
async def create_item(
    data: ItemCreate, service: ItemServiceDep, request: Request, response: Response
) -> ItemRead:
    item = await service.create(data)
    response.headers["Location"] = request.url_for("get_item", item_id=item.id).path
    return ItemRead.model_validate(item)


@router.get("")
async def list_items(
    service: ItemServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    search: Annotated[str | None, Query(description="Part of the name")] = None,
) -> Page[ItemRead]:
    items, total = await service.find(search, limit, offset)
    return Page(
        items=[ItemRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{item_id}",
    responses={404: {"model": ErrorResponse, "description": "Item not found"}},
)
async def get_item(item_id: UUID, service: ItemServiceDep) -> ItemRead:
    return ItemRead.model_validate(await service.get(item_id))


@router.patch(
    "/{item_id}",
    responses={
        404: {"model": ErrorResponse, "description": "Item not found"},
        409: {"model": ErrorResponse, "description": "Name already taken"},
    },
)
async def update_item(
    item_id: UUID, data: ItemUpdate, service: ItemServiceDep
) -> ItemRead:
    return ItemRead.model_validate(await service.update(item_id, data))


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse, "description": "Item not found"}},
)
async def delete_item(item_id: UUID, service: ItemServiceDep) -> None:
    await service.delete(item_id)

"""The business rules on their own, without HTTP."""

import asyncio
from decimal import Decimal
from uuid import uuid4

import pytest

from app.core.errors import ConflictError, NotFoundError
from app.repositories.item_repository import InMemoryItemRepository
from app.schemas.item import ItemCreate, ItemUpdate
from app.services.item_service import ItemService

# Runs the async tests. This marker comes with anyio, which FastAPI installs.
pytestmark = pytest.mark.anyio

LAMP = ItemCreate(name="Lamp", price=Decimal("9.99"))


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def service() -> ItemService:
    return ItemService(InMemoryItemRepository())


async def test_create_stores_the_item(service: ItemService) -> None:
    item = await service.create(LAMP)

    assert await service.get(item.id) == item
    assert item.price == Decimal("9.99")


async def test_name_must_be_unique_ignoring_case(service: ItemService) -> None:
    await service.create(LAMP)

    with pytest.raises(ConflictError) as caught:
        await service.create(ItemCreate(name="lAMP", price=Decimal("1")))

    assert caught.value.code == "item_name_taken"


async def test_requests_at_the_same_time_cannot_take_the_same_name(
    service: ItemService,
) -> None:
    results = await asyncio.gather(
        *(service.create(LAMP) for _ in range(10)), return_exceptions=True
    )

    assert sum(isinstance(result, ConflictError) for result in results) == 9
    assert (await service.find(None, limit=10, offset=0))[1] == 1


async def test_update_keeps_fields_that_were_not_sent(service: ItemService) -> None:
    item = await service.create(
        ItemCreate(name="Lamp", description="Warm light", price=Decimal("9.99"))
    )

    updated = await service.update(item.id, ItemUpdate(in_stock=False))

    assert updated.in_stock is False
    assert updated.description == "Warm light"
    assert updated.created_at == item.created_at


async def test_update_rejects_the_name_of_another_item(service: ItemService) -> None:
    await service.create(LAMP)
    chair = await service.create(ItemCreate(name="Chair", price=Decimal("50")))

    with pytest.raises(ConflictError):
        await service.update(chair.id, ItemUpdate(name="LAMP"))

    assert await service.get(chair.id) == chair


async def test_unknown_id_raises_not_found(service: ItemService) -> None:
    with pytest.raises(NotFoundError):
        await service.get(uuid4())
    with pytest.raises(NotFoundError):
        await service.update(uuid4(), ItemUpdate(name="Chair"))
    with pytest.raises(NotFoundError):
        await service.delete(uuid4())

"""Business rules for items. Nothing here knows about HTTP."""

from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.core.errors import ConflictError, NotFoundError
from app.repositories.item_repository import Item, ItemRepository
from app.schemas.item import ItemCreate, ItemUpdate


class ItemService:
    def __init__(self, repository: ItemRepository) -> None:
        self._repository = repository

    async def create(self, data: ItemCreate) -> Item:
        await self._check_name_is_free(data.name)
        now = datetime.now(UTC)
        item = Item(
            id=uuid4(),
            name=data.name,
            description=data.description,
            price=data.price,
            in_stock=data.in_stock,
            created_at=now,
            updated_at=now,
        )
        await self._repository.add(item)
        return item

    async def get(self, item_id: UUID) -> Item:
        item = await self._repository.get(item_id)
        if item is None:
            raise item_not_found(item_id)
        return item

    async def find(
        self, search: str | None, limit: int, offset: int
    ) -> tuple[list[Item], int]:
        return await self._repository.find(search, limit, offset)

    async def update(self, item_id: UUID, data: ItemUpdate) -> Item:
        item = await self.get(item_id)
        # Fields that were not sent are left out of this dict.
        changes = data.model_dump()
        if not changes:
            return item
        if "name" in changes:
            await self._check_name_is_free(changes["name"], except_id=item_id)
        updated = replace(item, **changes, updated_at=datetime.now(UTC))
        await self._repository.update(updated)
        return updated

    async def delete(self, item_id: UUID) -> None:
        if not await self._repository.delete(item_id):
            raise item_not_found(item_id)

    async def _check_name_is_free(
        self, name: str, except_id: UUID | None = None
    ) -> None:
        """Names are unique, ignoring case. An item may keep its own name."""
        existing = await self._repository.get_by_name(name)
        if existing is not None and existing.id != except_id:
            raise ConflictError(
                "item_name_taken", f"An item named '{existing.name}' already exists."
            )


def item_not_found(item_id: UUID) -> NotFoundError:
    return NotFoundError("item_not_found", f"Item {item_id} does not exist.")

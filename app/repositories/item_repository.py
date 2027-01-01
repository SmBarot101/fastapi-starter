"""Item storage: the interface, and a version that keeps items in memory."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class Item:
    """An item as the app stores it. Frozen, so changes must go through update()."""

    id: UUID
    name: str
    description: str | None
    price: Decimal
    in_stock: bool
    created_at: datetime
    updated_at: datetime


class ItemRepository(Protocol):
    """What the service needs from storage.

    Any class with these methods will do. They are async so that a database
    version can wait for the network without changing the service or routes.
    """

    async def add(self, item: Item) -> None: ...

    async def get(self, item_id: UUID) -> Item | None: ...

    async def get_by_name(self, name: str) -> Item | None:
        """Find an item by its full name, ignoring case."""
        ...

    async def find(
        self, search: str | None, limit: int, offset: int
    ) -> tuple[list[Item], int]:
        """Return one page, oldest first, and the number of matches in total."""
        ...

    async def update(self, item: Item) -> None: ...

    async def delete(self, item_id: UUID) -> bool:
        """Return False if there was nothing to delete."""
        ...


class InMemoryItemRepository:
    """Keeps items in a dict. Everything is lost when the app stops.

    No method waits for anything, so no other request can run between checking
    that a name is free and saving the item.
    """

    def __init__(self) -> None:
        self._items: dict[UUID, Item] = {}

    async def add(self, item: Item) -> None:
        self._items[item.id] = item

    async def get(self, item_id: UUID) -> Item | None:
        return self._items.get(item_id)

    async def get_by_name(self, name: str) -> Item | None:
        wanted = name.casefold()
        for item in self._items.values():
            if item.name.casefold() == wanted:
                return item
        return None

    async def find(
        self, search: str | None, limit: int, offset: int
    ) -> tuple[list[Item], int]:
        wanted = (search or "").casefold()
        matches = [
            item for item in self._items.values() if wanted in item.name.casefold()
        ]
        return matches[offset : offset + limit], len(matches)

    async def update(self, item: Item) -> None:
        self._items[item.id] = item

    async def delete(self, item_id: UUID) -> bool:
        return self._items.pop(item_id, None) is not None

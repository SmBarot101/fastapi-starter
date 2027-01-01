"""Dependency providers: how routes get the objects they need."""

from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings
from app.repositories.item_repository import ItemRepository
from app.services.item_service import ItemService


async def get_settings(request: Request) -> Settings:
    """Return the settings that create_app() stored on the app."""
    settings: Settings = request.app.state.settings
    return settings


async def get_item_repository(request: Request) -> ItemRepository:
    """Return the store that create_app() made for this app."""
    repository: ItemRepository = request.app.state.item_repository
    return repository


async def get_item_service(
    repository: Annotated[ItemRepository, Depends(get_item_repository)],
) -> ItemService:
    return ItemService(repository)


SettingsDep = Annotated[Settings, Depends(get_settings)]
ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]

"""Combines all version 1 routes under /api/v1."""

from fastapi import APIRouter

from app.api.routes import items

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(items.router)

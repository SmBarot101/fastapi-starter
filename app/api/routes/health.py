"""Health check, used by people, load balancers and containers."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app import __version__
from app.api.deps import SettingsDep
from app.core.config import Environment

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    environment: Environment


@router.get("/health")
async def read_health(settings: SettingsDep) -> HealthResponse:
    """Report that the app is running, and which version."""
    return HealthResponse(
        status="ok",
        version=__version__,
        environment=settings.environment,
    )

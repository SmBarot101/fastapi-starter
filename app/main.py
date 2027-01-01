"""The app factory. This is the one place where all the parts are connected."""

from fastapi import FastAPI

from app import __version__
from app.api.routes import health
from app.core.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build a new app.

    The server calls this with no arguments, so settings come from the
    environment. Tests pass their own settings instead.
    """
    if settings is None:
        settings = Settings()

    app = FastAPI(title=settings.app_name, version=__version__)
    app.state.settings = settings
    app.include_router(health.router)
    return app

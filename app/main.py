"""The app factory. This is the one place where all the parts are connected."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.router import api_router
from app.api.routes import health
from app.core.config import Settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import REQUEST_ID_HEADER, request_context
from app.repositories.item_repository import InMemoryItemRepository, ItemRepository


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build a new app.

    The server calls this with no arguments, so settings come from the
    environment. Tests pass their own settings instead.
    """
    if settings is None:
        settings = Settings()

    configure_logging(settings.log_level)

    app = FastAPI(title=settings.app_name, version=__version__)
    app.state.settings = settings
    # To use a database, create that version of the repository here instead.
    item_repository: ItemRepository = InMemoryItemRepository()
    app.state.item_repository = item_repository

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "PATCH", "DELETE"],
            allow_headers=[REQUEST_ID_HEADER],
            expose_headers=[REQUEST_ID_HEADER],
        )
    # The middleware added last runs first. Keep this one last, so that CORS
    # responses also get a request ID and a log line.
    app.middleware("http")(request_context)

    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(api_router)
    return app

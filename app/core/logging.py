"""Logging setup."""

import logging


def configure_logging(level: str) -> None:
    """Print log lines to the terminal, at the chosen level for our own code."""
    # Other libraries stay at the default level, WARNING.
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("app").setLevel(level)

    # Our middleware already logs each request, so turn off the server's line.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

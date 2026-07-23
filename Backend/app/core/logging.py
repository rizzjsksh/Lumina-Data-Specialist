"""Structured logging configuration built on top of ``structlog``.

The goal is machine-parseable JSON logs in production, pretty console output
in local development, and a single entry point so every module simply does::

    from app.core.logging import get_logger
    logger = get_logger(__name__)
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog

from app.core.config import get_settings


def _configure_stdlib(level: str) -> None:
    """Tame the standard-library root logger so third-party libs play nicely."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )


def _configure_structlog(debug: bool, level: str) -> None:
    """Configure structlog with sane defaults."""
    processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    if debug:
        # Developer-friendly console rendering.
        processors.append(structlog.dev.ConsoleRenderer(colors=True))
    else:
        # Production JSON output.
        processors.extend(
            [
                structlog.processors.dict_tracebacks,
                structlog.processors.JSONRenderer(),
            ]
        )

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def setup_logging() -> None:
    """Initialise global logging. Call once at startup (see lifespan)."""
    settings = get_settings()
    _configure_stdlib(settings.app_log_level)
    _configure_structlog(settings.app_debug, settings.app_log_level)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a bound logger. Use ``__name__`` as the module identifier."""
    return structlog.get_logger(name)

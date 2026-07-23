"""Application lifespan handler.

Owns startup/shutdown orchestration: logging, DB pools, the DI container, and
graceful drain.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI

from app.core.logging import get_logger, setup_logging
from app.core.container import container

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Run startup tasks, yield control, then run shutdown tasks."""
    setup_logging()
    logger.info("app.starting")

    # Wire up the dependency container (DB clients, services, etc.).
    # Use a short timeout so the server starts even if external services are slow.
    import asyncio

    try:
        await asyncio.wait_for(container.startup(), timeout=10.0)
    except asyncio.TimeoutError:
        logger.warning("container.startup.timed_out_after_10s")
    except Exception:
        logger.exception("container.startup.failed")

    # Bootstrap the tool registry with all built-in placeholder tools.
    from app.tools.bootstrap import register_all_tools

    register_all_tools()
    logger.info("app.tools_registered")

    logger.info("app.ready")
    yield

    logger.info("app.stopping")
    await container.shutdown()
    logger.info("app.stopped")

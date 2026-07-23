"""FastAPI application factory and module entrypoint.

Run with::

    uvicorn app.main:app --reload

The factory pattern keeps the app cleanly constructable for tests.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_exception_handlers
from app.api.routers import (
    auth,
    chat,
    dashboard,
    files,
    meta,
    organizations,
    reports,
    tools,
)
from app.platform.api import router as platform_router
from app.core.config import get_settings
from app.core.lifespan import lifespan
from app.core.middleware import LoggingMiddleware, RequestIdMiddleware


def create_app() -> FastAPI:
    """Build and return the configured FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.app_debug,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # ---- Middleware (outer -> inner, registered bottom-up) ----
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---- Routers ----
    app.include_router(meta.router)
    app.include_router(auth.router)
    app.include_router(organizations.router)
    app.include_router(chat.router)
    app.include_router(reports.router)
    app.include_router(files.router)
    app.include_router(dashboard.router)
    app.include_router(tools.router)
    app.include_router(platform_router)

    # ---- Errors ----
    register_exception_handlers(app)

    return app


# The ASGI entrypoint that uvicorn references.
app = create_app()

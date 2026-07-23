"""Shared pytest fixtures.

A ``TestClient`` already wired into the ASGI app; the DB-backed container is
not started here so tests stay fast and deterministic.
"""

from __future__ import annotations

import os

os.environ.setdefault("APP_ENV", "local")
os.environ.setdefault("APP_DEBUG", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-8-chars")

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture(scope="session")
def app():
    """Build the FastAPI instance once per session."""
    return create_app()


@pytest.fixture(scope="session")
def client(app) -> TestClient:
    """Synchronous TestClient bound to the session app."""
    return TestClient(app)

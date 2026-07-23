"""Smoke tests for the meta + placeholder routers.

These verify the platform is wired correctly without exercising any business
logic — perfect for the foundation milestone.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["status"] == "ok"
    assert body["data"]["version"]


def test_version(client: TestClient) -> None:
    res = client.get("/version")
    assert res.status_code == 200
    assert res.json()["data"]["version"]


def test_unknown_route_returns_envelope(client: TestClient) -> None:
    res = client.get("/does-not-exist")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "http_error"


def test_required_request_id_header(client: TestClient) -> None:
    res = client.get("/health")
    assert "X-Request-ID" in res.headers


def test_tools_listed_when_unauthenticated(client: TestClient) -> None:
    """``/tools`` requires auth — placeholder router still 401s cleanly."""
    res = client.get("/tools")
    # Missing Bearer token -> our exception handler kicks in.
    assert res.status_code in (401, 403)

"""Re-usable API response envelopes.

A single :class:`Envelope` shape is used across every endpoint so clients can
write one parser.
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Envelope(BaseModel, Generic[T]):
    """Standard success envelope wrapping every response body."""

    success: bool = True
    data: T | None = None
    message: str | None = None
    meta: dict[str, Any] = Field(default_factory=dict)


class ErrorEnvelope(BaseModel):
    """Standard error envelope, returned for any non-2xx response."""

    success: bool = False
    error: dict[str, Any]

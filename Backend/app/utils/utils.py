"""Generic helpers shared across the codebase."""

from __future__ import annotations

from uuid import UUID


def is_valid_uuid(value: str) -> bool:
    """Return True when ``value`` parses as a UUID."""
    try:
        UUID(value)
        return True
    except ValueError:
        return False

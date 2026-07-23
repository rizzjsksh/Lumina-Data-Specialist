"""JWT creation and verification (access + refresh tokens).

Tokens are HS256 signed using the application ``secret_key`` and carry the
user id, organization id (tenant), and role for downstream authorization.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from jose import JWTError, jwt

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError


def _create_token(
    subject: str,
    *,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": now,
        "exp": now + expires_delta,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(
    user_id: UUID,
    organization_id: UUID,
    role: str,
) -> str:
    settings = get_settings()
    return _create_token(
        str(user_id),
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        extra_claims={"org": str(organization_id), "role": role, "type": "access"},
    )


def create_refresh_token(user_id: UUID, organization_id: UUID) -> str:
    settings = get_settings()
    return _create_token(
        str(user_id),
        expires_delta=timedelta(days=settings.refresh_token_expire_days),
        extra_claims={"org": str(organization_id), "type": "refresh"},
    )


def decode_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT. Raises :class:`AuthenticationError` on failure."""
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError as exc:
        raise AuthenticationError("Invalid or expired token") from exc

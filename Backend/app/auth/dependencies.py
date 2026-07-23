"""Request-scoped authentication principal and FastAPI dependencies.

The ``Principal`` dataclass is the in-memory representation of the caller,
used throughout the request lifecycle. ``get_current_principal`` is the
FastAPI dependency most protected endpoints use.

Supports dual auth: Supabase Auth (RS256/JWKS) or legacy JWT (HS256).
Controlled by USE_SUPABASE_AUTH feature flag.
"""

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, Header, HTTPException, status

from app.auth.supabase import verify_supabase_jwt
from app.auth.tokens import decode_token
from app.core.config import get_settings
from app.core.context import set_request_context
from app.core.exceptions import AuthenticationError
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class Principal:
    """The authenticated caller."""

    user_id: UUID
    organization_id: UUID
    role: str
    email: str
    plan: str = "starter"
    tenant_id: UUID | None = None


def _extract_bearer_token(authorization: str | None) -> str | None:
    """Extract Bearer token from Authorization header."""
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    return authorization.split(" ", 1)[1]


def _principal_from_claims(claims: dict, email: str) -> Principal:
    """Build Principal from token claims (shared by both auth modes)."""
    user_id_str = claims.get("sub")
    if not user_id_str:
        raise AuthenticationError("Token missing user ID")

    try:
        user_id = UUID(user_id_str)
    except ValueError as exc:
        raise AuthenticationError("Invalid user ID in token") from exc

    app_metadata = claims.get("app_metadata", {})
    org_id_str = app_metadata.get("organization_id")
    role = app_metadata.get("role", "member")
    plan = app_metadata.get("plan", "starter")

    organization_id = None
    if org_id_str:
        try:
            organization_id = UUID(org_id_str)
        except ValueError:
            pass

    return Principal(
        user_id=user_id,
        organization_id=organization_id or UUID("00000000-0000-0000-0000-000000000000"),
        role=role,
        email=email,
        plan=plan,
        tenant_id=organization_id,
    )


async def get_current_principal(
    authorization: Annotated[str | None, Header()] = None,
    access_token_cookie: Annotated[str | None, Cookie()] = None,
) -> Principal:
    """Resolve the ``Principal`` from Supabase JWT (Bearer or HttpOnly cookie).

    Supports dual auth via USE_SUPABASE_AUTH feature flag:
    - true: Validate Supabase RS256 JWT via JWKS
    - false: Validate legacy HS256 JWT

    Endpoint signature usage::

        @router.get(...)
        async def handler(principal: Principal = Depends(get_current_principal)):
            ...
    """
    settings = get_settings()
    
    # Try cookie first (HttpOnly), then header
    token = access_token_cookie or _extract_bearer_token(authorization)
    
    if not token:
        raise AuthenticationError("Missing Bearer token")

    if settings.use_supabase_auth:
        # Supabase Auth mode: RS256 via JWKS
        try:
            claims = await verify_supabase_jwt(token)
        except AuthenticationError:
            raise
        except Exception as exc:
            logger.warning("supabase.jwt_verification.failed", error=str(exc))
            raise AuthenticationError("Invalid or expired token") from exc
        
        email = claims.get("email", "")
        principal = _principal_from_claims(claims, email)
    else:
        # Legacy mode: HS256 with secret_key
        try:
            claims = decode_token(token)
        except AuthenticationError:
            raise
        except Exception as exc:
            logger.warning("legacy.jwt_verification.failed", error=str(exc))
            raise AuthenticationError("Invalid or expired token") from exc

        if claims.get("type") != "access":
            raise AuthenticationError("Wrong token type; expected access token")

        email = claims.get("email", "")
        principal = _principal_from_claims(claims, email)

    # Propagate into contextvars for logging correlation.
    set_request_context(
        user_id=str(principal.user_id),
        tenant_id=str(principal.organization_id),
    )
    return principal


async def get_current_user_id(
    authorization: Annotated[str | None, Header()] = None,
    access_token_cookie: Annotated[str | None, Cookie()] = None,
) -> UUID:
    """Get just the user_id from the token (for lighter-weight deps)."""
    principal = await get_current_principal(authorization, access_token_cookie)
    return principal.user_id


async def get_current_organization_id(
    authorization: Annotated[str | None, Header()] = None,
    access_token_cookie: Annotated[str | None, Cookie()] = None,
) -> UUID:
    """Get just the organization_id from the token."""
    principal = await get_current_principal(authorization, access_token_cookie)
    if not principal.organization_id or principal.organization_id == UUID("00000000-0000-0000-0000-000000000000"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No organization associated with user",
        )
    return principal.organization_id


# Backward compatible sync version for existing code
def get_current_principal_sync(
    authorization: Annotated[str | None, Header()] = None,
) -> Principal:
    """Sync version - DEPRECATED: Use async version instead."""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(get_current_principal(authorization))


PrincipalDep = Annotated[Principal, Depends(get_current_principal)]
UserIdDep = Annotated[UUID, Depends(get_current_user_id)]
OrgIdDep = Annotated[UUID, Depends(get_current_organization_id)]

"""Supabase Auth integration for JWT verification and user management.

This module provides Supabase Auth integration for the Lumina platform.
Supabase is the single source of truth for authentication.
FastAPI validates Supabase JWTs and constructs Principal objects.
"""

from __future__ import annotations

import os
from typing import Any, Optional
from uuid import UUID

import httpx
from jose import JWTError, jwt
from supabase import create_client, Client
from fastapi import Response

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError
from app.core.logging import get_logger

logger = get_logger(__name__)

# Global Supabase client (service role for admin operations)
_supabase_admin: Optional[Client] = None


def get_supabase_admin() -> Client:
    """Get or create the Supabase admin client (service role key)."""
    global _supabase_admin
    if _supabase_admin is None:
        settings = get_settings()
        _supabase_admin = create_client(
            settings.supabase_url,
            settings.supabase_service_role_key,
        )
    return _supabase_admin


async def get_supabase_jwks() -> dict[str, Any]:
    """Fetch Supabase JWKS (JSON Web Key Set) for JWT verification."""
    settings = get_settings()
    jwks_url = settings.supabase_jwks_url
    
    async with httpx.AsyncClient() as client:
        response = await client.get(jwks_url, timeout=10.0)
        response.raise_for_status()
        return response.json()


async def verify_supabase_jwt(token: str) -> dict[str, Any]:
    """Verify a Supabase JWT token and return its claims.
    
    Supabase uses RS256 with JWKS. We fetch the public keys and verify.
    """
    settings = get_settings()
    
    # For local development, we can use the JWT secret if available
    # In production, always use JWKS
    if settings.app_env == "local" and settings.supabase_jwt_secret:
        try:
            return jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
            )
        except JWTError as exc:
            raise AuthenticationError("Invalid or expired token") from exc
    
    # Production: Use JWKS
    try:
        jwks = await get_supabase_jwks()
        
        # Get the key ID from token header
        from jose import jwk
        from jose.utils import base64url_decode
        
        # Parse token header to get kid
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        
        if not kid:
            raise AuthenticationError("Token missing key ID")
        
        # Find matching key
        key_data = None
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                key_data = key
                break
        
        if not key_data:
            raise AuthenticationError("Unable to find matching key")
        
        # Construct public key
        public_key = jwk.construct(key_data)
        
        # Verify token
        message, encoded_sig = token.rsplit(".", 1)
        decoded_sig = base64url_decode(encoded_sig.encode())
        
        if not public_key.verify(message.encode(), decoded_sig):
            raise AuthenticationError("Invalid token signature")
        
        # Decode claims
        claims = jwt.get_unverified_claims(token)
        
        # Validate standard claims
        import time
        now = int(time.time())
        
        if claims.get("exp", 0) < now:
            raise AuthenticationError("Token expired")
        
        if claims.get("aud") != "authenticated":
            raise AuthenticationError("Invalid audience")
        
        return claims
        
    except JWTError as exc:
        raise AuthenticationError("Invalid or expired token") from exc


class SupabaseAuthService:
    """Service for Supabase Auth admin operations.
    
    This service handles admin-level operations that require the service role key:
    - Creating users with organization metadata
    - Getting user details
    - Password reset emails
    - Updating user metadata
    
    NOTE: sign_in, sign_up, refresh_session, sign_out are handled by the
    auth router which proxies to Supabase and manages HttpOnly cookies.
    """
    
    def __init__(self):
        self.admin = get_supabase_admin()
    
    async def reset_password_email(self, email: str) -> None:
        """Send a password reset email via Supabase."""
        try:
            self.admin.auth.admin.generate_link({
                "type": "recovery",
                "email": email,
            })
        except Exception as exc:
            logger.error("supabase.reset_password.failed", email=email, error=str(exc))
            raise AuthenticationError("Failed to send reset email") from exc
    
    async def get_user(self, access_token: str) -> dict[str, Any]:
        """Get user info from access token."""
        try:
            from app.core.container import container
            user_client = container.supabase_anon
            user_client.auth.set_session(access_token, "")
            response = user_client.auth.get_user()
            
            if response.user is None:
                raise AuthenticationError("User not found")
            
            return {
                "user_id": response.user.id,
                "email": response.user.email,
                "user_metadata": response.user.user_metadata,
                "app_metadata": response.user.app_metadata,
            }
        except Exception as exc:
            logger.error("supabase.get_user.failed", error=str(exc))
            raise AuthenticationError("Failed to get user") from exc
    
    async def get_user_by_id(self, user_id: str) -> dict[str, Any]:
        """Get user info by user_id using admin client."""
        try:
            response = self.admin.auth.admin.get_user_by_id(user_id)
            
            if response.user is None:
                raise AuthenticationError("User not found")
            
            return {
                "user_id": response.user.id,
                "email": response.user.email,
                "user_metadata": response.user.user_metadata,
                "app_metadata": response.user.app_metadata,
            }
        except Exception as exc:
            logger.error("supabase.get_user_by_id.failed", user_id=user_id, error=str(exc))
            raise AuthenticationError("Failed to get user") from exc
    
    async def create_organization_user(
        self,
        user_id: str,
        organization_id: UUID,
        role: str = "owner",
        plan: str = "starter",
    ) -> None:
        """Add organization metadata to user's app_metadata."""
        try:
            # Update user's app_metadata with organization info
            self.admin.auth.admin.update_user_by_id(user_id, {
                "app_metadata": {
                    "organization_id": str(organization_id),
                    "role": role,
                    "plan": plan,
                }
            })
        except Exception as exc:
            logger.error(
                "supabase.set_org_metadata.failed",
                user_id=user_id,
                org_id=str(organization_id),
                error=str(exc),
            )
            # Don't raise - this is supplementary


def set_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
    access_expires_minutes: int = 30,
    refresh_expires_days: int = 7,
) -> None:
    """Set HttpOnly auth cookies on response.
    
    Args:
        response: FastAPI Response object
        access_token: Supabase access token
        refresh_token: Supabase refresh token
        access_expires_minutes: Access token expiry in minutes
        refresh_expires_days: Refresh token expiry in days
    """
    settings = get_settings()
    is_production = settings.app_env == "production"
    
    # Access token cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=is_production,
        samesite="lax",
        max_age=access_expires_minutes * 60,
        path="/",
    )
    
    # Refresh token cookie
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=is_production,
        samesite="lax",
        max_age=refresh_expires_days * 24 * 60 * 60,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    """Clear auth cookies on logout."""
    response.delete_cookie(key="access_token", path="/", httponly=True, secure=True, samesite="lax")
    response.delete_cookie(key="refresh_token", path="/", httponly=True, secure=True, samesite="lax")


# Singleton instance
_supabase_auth_service: Optional[SupabaseAuthService] = None


def get_supabase_auth_service() -> SupabaseAuthService:
    """Get the Supabase Auth service singleton."""
    global _supabase_auth_service
    if _supabase_auth_service is None:
        _supabase_auth_service = SupabaseAuthService()
    return _supabase_auth_service
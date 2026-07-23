"""Auth router — login, register, refresh, logout proxying to Supabase Auth.

All auth operations proxy to Supabase and manage HttpOnly cookies.
FastAPI remains the central backend - frontend never calls Supabase directly.
"""

from fastapi import APIRouter, Response, status
from supabase_auth.errors import AuthApiError

from app.api.dependencies import DBSession
from app.auth.dependencies import PrincipalDep
from app.auth.supabase import get_supabase_auth_service, set_auth_cookies, clear_auth_cookies
from app.core.config import get_settings
from app.core.responses import Envelope
from app.core.logging import get_logger
from app.schemas.schemas import LoginRequest, RegisterRequest, TokenResponse, UserProfile

logger = get_logger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


def _get_user_client():
    """Get the cached Supabase anon client from the DI container."""
    from app.core.container import container
    return container.supabase_anon


@router.post(
    "/login",
    response_model=Envelope[TokenResponse],
    status_code=status.HTTP_200_OK,
    summary="Authenticate and receive tokens",
)
async def login(payload: LoginRequest, response: Response) -> Envelope[TokenResponse]:
    """Verify credentials with Supabase and set HttpOnly auth cookies."""
    logger.info("auth.login.attempt", email=payload.email)
    
    try:
        client = _get_user_client()
        result = client.auth.sign_in_with_password({
            "email": payload.email,
            "password": payload.password,
        })
    except AuthApiError as exc:
        logger.warning("auth.login.supabase_error", email=payload.email, error=str(exc))
        return Response(
            content='{"success":false,"error":{"code":"auth_error","message":"Invalid credentials","status":401}}',
            status_code=401,
            media_type="application/json",
        )
    except Exception as exc:
        logger.error("auth.login.error", email=payload.email, error=str(exc))
        return Response(
            content='{"success":false,"error":{"code":"internal_error","message":"Login failed","status":500}}',
            status_code=500,
            media_type="application/json",
        )
    
    if not result.session:
        logger.warning("auth.login.failed", email=payload.email, reason="no_session")
        return Response(
            content='{"success":false,"error":{"code":"auth_error","message":"Invalid credentials","status":401}}',
            status_code=401,
            media_type="application/json",
        )
    
    # Set HttpOnly cookies
    set_auth_cookies(
        response,
        result.session.access_token,
        result.session.refresh_token,
        access_expires_minutes=result.session.expires_in // 60,
        refresh_expires_days=7,
    )
    
    logger.info("auth.login.success", email=payload.email, user_id=result.user.id if result.user else None)
    
    return Envelope(
        data=TokenResponse(
            access_token=result.session.access_token,
            refresh_token=result.session.refresh_token,
            expires_in=result.session.expires_in,
        ),
        message="Login successful",
    )


@router.post(
    "/register",
    response_model=Envelope[TokenResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new account",
)
async def register(payload: RegisterRequest, session: DBSession, response: Response) -> Envelope[TokenResponse]:
    """Register a new user with Supabase Auth, create organization, set cookies."""
    from uuid import uuid4
    
    logger.info("auth.register.request", email=payload.email)
    
    try:
        client = _get_user_client()
        result = client.auth.sign_up({
            "email": payload.email,
            "password": payload.password,
            "options": {
                "data": {"full_name": payload.full_name},
                "email_redirect_to": f"{get_settings().app_host}:{get_settings().app_port}/verify-email",
            },
        })
        
        if not result.user:
            logger.error("auth.register.failed", email=payload.email, reason="no_user_returned")
            from app.core.exceptions import AuthenticationError
            raise AuthenticationError("Failed to create user")
        
        logger.info("auth.register.user_created", email=payload.email, user_id=result.user.id)
        
        # Create organization for the new user
        from app.models.models import Organization, User
        from app.auth.passwords import hash_password
        
        org_id = uuid4()
        user_id = uuid4()
        
        org = Organization(
            id=org_id,
            name=f"{payload.full_name}'s Organization",
            slug=f"org-{org_id.hex[:8]}",
            plan="starter",
        )
        session.add(org)
        
        user = User(
            id=user_id,
            organization_id=org_id,
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
            role="owner",
        )
        session.add(user)
        
        await session.commit()
        
        logger.info("auth.register.org_created", email=payload.email, org_id=str(org_id), user_id=str(user_id))
        
        # Update Supabase user metadata with organization
        auth_service = get_supabase_auth_service()
        await auth_service.create_organization_user(result.user.id, org_id, "owner", "starter")
        
        # If email confirmed, we have a session; otherwise need to sign in
        if result.session:
            access_token = result.session.access_token
            refresh_token = result.session.refresh_token
            expires_in = result.session.expires_in
        else:
            # Email not confirmed yet - sign in to get tokens
            sign_in_result = client.auth.sign_in_with_password({
                "email": payload.email,
                "password": payload.password,
            })
            if not sign_in_result.session:
                logger.error("auth.register.session_failed", email=payload.email)
                from app.core.exceptions import AuthenticationError
                raise AuthenticationError("Failed to create session after registration")
            access_token = sign_in_result.session.access_token
            refresh_token = sign_in_result.session.refresh_token
            expires_in = sign_in_result.session.expires_in
        
        # Set HttpOnly cookies
        set_auth_cookies(
            response,
            access_token,
            refresh_token,
            access_expires_minutes=expires_in // 60,
            refresh_expires_days=7,
        )
        
        logger.info("auth.register.success", email=payload.email, user_id=str(user_id))
        
        return Envelope(
            data=TokenResponse(
                access_token=access_token,
                refresh_token=refresh_token,
                expires_in=expires_in,
            ),
            message="Registration successful",
        )
        
    except AuthApiError as exc:
        logger.warning("auth.register.supabase_error", email=payload.email, error=str(exc))
        code = 429 if "rate limit" in str(exc).lower() else 400
        msg = "Too many requests. Please try again later." if code == 429 else str(exc)
        return Response(
            content='{"success":false,"error":{"code":"auth_error","message":"' + msg.replace('"', "'") + '","status":' + str(code) + '}}',
            status_code=code,
            media_type="application/json",
        )
    except Exception as exc:
        logger.error("auth.register.error", email=payload.email, error=str(exc))
        return Response(
            content='{"success":false,"error":{"code":"internal_error","message":"Registration failed","status":500}}',
            status_code=500,
            media_type="application/json",
        )


@router.post(
    "/refresh",
    response_model=Envelope[TokenResponse],
    summary="Exchange a refresh token for a new access token",
)
async def refresh(response: Response, refresh_token: str | None = None) -> Envelope[TokenResponse]:
    """Refresh access token using refresh token from cookie or body."""
    # Try to get refresh token from cookie if not provided
    if not refresh_token:
        from fastapi import Cookie
        # Note: This endpoint will be called with refresh_token in body or cookie
        pass
    
    # In practice, refresh token comes from HttpOnly cookie
    # The middleware handles automatic refresh, but this endpoint allows manual refresh
    client = _get_user_client()
    
    if not refresh_token:
        from app.core.exceptions import AuthenticationError
        raise AuthenticationError("Refresh token required")
    
    result = client.auth.refresh_session(refresh_token)
    
    if not result.session:
        from app.core.exceptions import AuthenticationError
        raise AuthenticationError("Failed to refresh session")
    
    # Set new HttpOnly cookies
    set_auth_cookies(
        response,
        result.session.access_token,
        result.session.refresh_token,
        access_expires_minutes=result.session.expires_in // 60,
        refresh_expires_days=7,
    )
    
    return Envelope(
        data=TokenResponse(
            access_token=result.session.access_token,
            refresh_token=result.session.refresh_token,
            expires_in=result.session.expires_in,
        ),
        message="Token refreshed",
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Invalidate the current session",
    response_class=Response,
)
async def logout(response: Response) -> Response:
    """Logout - clear HttpOnly cookies."""
    clear_auth_cookies(response)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/forgot-password",
    status_code=status.HTTP_200_OK,
    summary="Request a password reset email",
)
async def forgot_password(email: str) -> Envelope[dict]:
    """Send password reset email via Supabase."""
    auth_service = get_supabase_auth_service()
    await auth_service.reset_password_email(email)
    return Envelope(data={}, message="If the email exists, a reset link has been sent")


@router.post(
    "/reset-password",
    status_code=status.HTTP_200_OK,
    summary="Reset password with token from email",
)
async def reset_password(access_token: str, new_password: str) -> Envelope[dict]:
    """Update password using Supabase (requires valid access token from magic link)."""
    client = _get_user_client()
    client.auth.set_session(access_token, "")
    result = client.auth.update_user({"password": new_password})
    
    if result.error:
        from app.core.exceptions import AuthenticationError
        raise AuthenticationError(result.error.message or "Failed to update password")
    
    return Envelope(data={}, message="Password updated successfully")


@router.post(
    "/verify-email",
    status_code=status.HTTP_200_OK,
    summary="Verify email address",
)
async def verify_email(token: str, type: str = "signup") -> Envelope[dict]:
    """Verify email via Supabase (handled by Supabase automatically via magic links)."""
    # Supabase handles email verification via magic links
    # This endpoint exists for API compatibility
    return Envelope(data={}, message="Email verification handled by Supabase")


@router.get(
    "/me",
    response_model=Envelope[UserProfile],
    status_code=status.HTTP_200_OK,
    summary="Get current authenticated user",
)
async def get_current_user(principal: PrincipalDep) -> Envelope[UserProfile]:
    """Get the current authenticated user's profile.
    
    Returns user info including organization details from token claims.
    """
    logger.info("auth.me.request", user_id=str(principal.user_id), org_id=str(principal.organization_id))
    
    try:
        auth_service = get_supabase_auth_service()
        user = await auth_service.get_user_by_id(str(principal.user_id))
        
        logger.info("auth.me.success", user_id=str(principal.user_id))
        
        return Envelope(
            data=UserProfile(
                id=principal.user_id,
                email=principal.email,
                organization_id=principal.organization_id,
                role=principal.role,
                plan=principal.plan,
                full_name=user.get("user_metadata", {}).get("full_name", ""),
            ),
            message="User profile retrieved",
        )
    except Exception as exc:
        logger.error("auth.me.failed", user_id=str(principal.user_id), error=str(exc))
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": {"code": "internal_error", "message": "Failed to retrieve user profile", "status": 500}},
        )

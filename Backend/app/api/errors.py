"""Global exception handlers and the unified error envelope factory.

Register these once from ``app.main.create_app``. They turn domain and
framework exceptions into a consistent JSON shape::

    { "success": false, "error": { "code": "...", "message": "...", ... } }
"""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppException
from app.core.logging import get_logger
from app.core.responses import ErrorEnvelope

logger = get_logger(__name__)


def _error_body(
    code: str,
    message: str,
    *,
    status_code: int,
    details: dict | None = None,
) -> ErrorEnvelope:
    return ErrorEnvelope(
        error={
            "code": code,
            "message": message,
            "status": status_code,
            **({"details": details} if details else {}),
        }
    )


async def app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
    """Handle every :class:`AppException` subclass consistently."""
    logger.warning(
        "app.error",
        error_code=exc.error_code,
        status=exc.status_code,
        details=exc.details,
    )
    body = _error_body(
        exc.error_code, exc.message,
        status_code=exc.status_code, details=exc.details,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=body.model_dump(),
    )


async def validation_exception_handler(
    _: Request, exc: RequestValidationError
) -> JSONResponse:
    """Translate Pydantic/FastAPI validation errors into our envelope."""
    body = _error_body(
        "validation_error",
        "Request validation failed.",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        details={"errors": exc.errors()},
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=body.model_dump(),
    )


async def http_exception_handler(
    _: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Wrap any Starlette/FastAPI HTTPException so the envelope stays uniform."""
    body = _error_body(
        "http_error",
        str(exc.detail),
        status_code=exc.status_code,
    )
    return JSONResponse(status_code=exc.status_code, content=body.model_dump())


async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    """Catch-all so the API never leaks a 500 with a raw stacktrace."""
    logger.exception("app.unhandled_error", error=str(exc))
    body = _error_body(
        "internal_error",
        "An internal error occurred.",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=body.model_dump(),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach every global handler to ``app``."""
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

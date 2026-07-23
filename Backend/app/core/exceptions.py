"""Custom exception hierarchy and unified error responses.

Every domain-level error derives from :class:`AppException`, which carries an
``error_code`` (machine-readable), ``message`` (human-readable), and an HTTP
``status_code``. The global exception handlers in ``app.main`` translate these
into a consistent JSON envelope.
"""

from __future__ import annotations


class AppException(Exception):
    """Base class for all application-level exceptions."""

    error_code: str = "app_error"
    status_code: int = 500
    message: str = "An unexpected error occurred."
    details: dict | None = None

    def __init__(
        self,
        message: str | None = None,
        *,
        details: dict | None = None,
        status_code: int | None = None,
        error_code: str | None = None,
    ) -> None:
        super().__init__(message or self.message)
        if message is not None:
            self.message = message
        if details is not None:
            self.details = details
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code


# --------------------------------------------------------------------------- #
# 4xx – Client errors
# --------------------------------------------------------------------------- #


class ValidationError(AppException):
    error_code = "validation_error"
    status_code = 422
    message = "Request validation failed."


class NotFoundError(AppException):
    error_code = "not_found"
    status_code = 404
    message = "Resource not found."


class ConflictError(AppException):
    error_code = "conflict"
    status_code = 409
    message = "Resource already exists or conflicts."


class AuthenticationError(AppException):
    error_code = "authentication_error"
    status_code = 401
    message = "Authentication failed or is required."


class AuthorizationError(AppException):
    error_code = "authorization_error"
    status_code = 403
    message = "You do not have permission to perform this action."


class TenantContextError(AppException):
    """Raised when a request lacks the multi-tenant context it requires."""

    error_code = "tenant_context_missing"
    status_code = 400
    message = "Tenant context (organization id) is required for this request."


# --------------------------------------------------------------------------- #
# 5xx – Server errors
# --------------------------------------------------------------------------- #


class DatabaseError(AppException):
    error_code = "database_error"
    status_code = 503
    message = "A database error occurred."


class LLMError(AppException):
    error_code = "llm_error"
    status_code = 502
    message = "The upstream language model call failed."


class ToolExecutionError(AppException):
    error_code = "tool_execution_error"
    status_code = 502
    message = "An agent tool failed during execution."

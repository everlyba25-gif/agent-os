"""
Domain and API Standard Exception Hierarchy
"""
from typing import Optional, Dict, Any

class AgentOSException(Exception):
    """Base exception for all Agent-OS custom domain and API errors."""
    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_SERVER_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}

class ResourceNotFoundError(AgentOSException):
    def __init__(self, resource: str, identifier: Any):
        super().__init__(
            message=f"{resource} '{identifier}' not found.",
            code="RESOURCE_NOT_FOUND",
            status_code=404,
            details={"resource": resource, "identifier": str(identifier)}
        )

class ResourceConflictError(AgentOSException):
    def __init__(self, resource: str, message: str, details: Optional[Dict[str, Any]] = None):
        merged_details = {"resource": resource}
        if details:
            merged_details.update(details)
        super().__init__(
            message=message,
            code="RESOURCE_CONFLICT",
            status_code=409,
            details=merged_details
        )

class ValidationFailedError(AgentOSException):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            code="VALIDATION_FAILED",
            status_code=422,
            details=details or {}
        )

class UnauthorizedAccessError(AgentOSException):
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(
            message=message,
            code="UNAUTHORIZED",
            status_code=401
        )


class InternalServiceError(AgentOSException):
    """Safe 500 error that avoids leaking raw internal exception details to clients."""

    def __init__(self, message: str = "Internal service error", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            code="INTERNAL_SERVICE_ERROR",
            status_code=500,
            details=details or {},
        )


class ExternalServiceError(AgentOSException):
    """502 error for upstream LLM, webhook, or external API failures."""

    def __init__(self, service: str, message: str = "Upstream service unavailable", details: Optional[Dict[str, Any]] = None):
        merged = {"service": service}
        if details:
            merged.update(details)
        super().__init__(
            message=message,
            code="EXTERNAL_SERVICE_ERROR",
            status_code=502,
            details=merged,
        )

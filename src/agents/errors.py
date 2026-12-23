"""
Structured Error Hierarchy for Agent OS
Provides typed exceptions for better error handling and debugging.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


class AgentOSError(Exception):
    """Base exception for all Agent OS errors."""

    def __init__(
        self,
        message: str,
        code: str = "AGENT_OS_ERROR",
        details: Optional[Dict[str, Any]] = None,
        suggestions: Optional[List[str]] = None,
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}
        self.suggestions = suggestions or []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error": True,
            "code": self.code,
            "message": self.message,
            "details": self.details,
            "suggestions": self.suggestions,
        }

    def __str__(self) -> str:
        return f"[{self.code}] {self.message}"


# ─── Configuration & Setup Errors ──────────────────────────────────────────────

class ConfigurationError(AgentOSError):
    """Raised when configuration is invalid or missing."""

    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        if config_key:
            details["config_key"] = config_key
        super().__init__(message, code="CONFIG_ERROR", details=details, **kwargs)


class MissingSecretError(ConfigurationError):
    """Raised when a required secret (API key, token) is missing."""

    def __init__(self, secret_name: str, **kwargs):
        super().__init__(
            f"Required secret '{secret_name}' is not configured",
            config_key=secret_name,
            code="MISSING_SECRET",
            **kwargs,
        )


# ─── Database Errors ──────────────────────────────────────────────────────────

class DatabaseError(AgentOSError):
    """Raised when database operations fail."""

    def __init__(
        self,
        message: str,
        operation: Optional[str] = None,
        table: Optional[str] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        if operation:
            details["operation"] = operation
        if table:
            details["table"] = table
        super().__init__(message, code="DATABASE_ERROR", details=details, **kwargs)


class ConnectionPoolError(DatabaseError):
    """Raised when connection pool is exhausted or deadlocked."""

    def __init__(self, message: str = "Connection pool exhausted", **kwargs):
        super().__init__(message, operation="acquire_connection", **kwargs)


class MigrationError(DatabaseError):
    """Raised when schema migration fails."""

    def __init__(self, message: str, migration_name: Optional[str] = None, **kwargs):
        details = kwargs.pop("details", {})
        if migration_name:
            details["migration"] = migration_name
        super().__init__(message, code="MIGRATION_ERROR", details=details, **kwargs)


# ─── Sandbox & Execution Errors ────────────────────────────────────────────────

class SandboxError(AgentOSError):
    """Base exception for sandbox-related errors."""

    def __init__(
        self,
        message: str,
        command: Optional[str] = None,
        cwd: Optional[str] = None,
        exit_code: Optional[int] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        if command:
            details["command"] = command[:200]
        if cwd:
            details["cwd"] = cwd
        if exit_code is not None:
            details["exit_code"] = exit_code
        super().__init__(message, code="SANDBOX_ERROR", details=details, **kwargs)


class SandboxTimeoutError(SandboxError):
    def __init__(self, timeout: int, command: Optional[str] = None, **kwargs):
        super().__init__(f"Command timed out after {timeout} seconds", command=command, code="SANDBOX_TIMEOUT", **kwargs)


class SandboxPermissionError(SandboxError):
    def __init__(self, message: str, command: Optional[str] = None, **kwargs):
        super().__init__(message, command=command, code="SANDBOX_PERMISSION_DENIED", **kwargs)


class SandboxResourceLimitError(SandboxError):
    def __init__(self, resource: str, limit: str, **kwargs):
        super().__init__(f"Sandbox {resource} limit exceeded: {limit}", code="SANDBOX_RESOURCE_LIMIT", details={"resource": resource, "limit": limit}, **kwargs)


# ─── Workflow & Orchestration Errors ──────────────────────────────────────────

class WorkflowError(AgentOSError):
    def __init__(
        self,
        message: str,
        workflow_id: Optional[str] = None,
        node_id: Optional[str] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        if workflow_id:
            details["workflow_id"] = workflow_id
        if node_id:
            details["node_id"] = node_id
        super().__init__(message, code="WORKFLOW_ERROR", details=details, **kwargs)


class WorkflowValidationError(WorkflowError):
    def __init__(self, message: str, **kwargs):
        super().__init__(message, code="WORKFLOW_VALIDATION_ERROR", **kwargs)


class WorkflowCycleError(WorkflowError):
    def __init__(self, cycle_nodes: List[str], **kwargs):
        super().__init__(f"Workflow contains cycle: {' -> '.join(cycle_nodes)}", code="WORKFLOW_CYCLE_DETECTED", details={"cycle_nodes": cycle_nodes}, **kwargs)


class NodeExecutionError(WorkflowError):
    def __init__(
        self,
        message: str,
        node_id: str,
        original_error: Optional[Exception] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        details["original_error"] = str(original_error) if original_error else None
        super().__init__(message, node_id=node_id, code="NODE_EXECUTION_ERROR", details=details, **kwargs)


class WorkflowCancelledError(WorkflowError):
    def __init__(self, workflow_id: str, reason: str = "Cancelled by user", **kwargs):
        super().__init__(reason, workflow_id=workflow_id, code="WORKFLOW_CANCELLED", **kwargs)


class HumanApprovalTimeoutError(WorkflowError):
    def __init__(self, workflow_id: str, node_id: str, timeout: int, **kwargs):
        super().__init__(f"Human approval timed out after {timeout} seconds", workflow_id=workflow_id, node_id=node_id, code="HUMAN_APPROVAL_TIMEOUT", details={"timeout_seconds": timeout}, **kwargs)


# ─── Memory & Storage Errors ──────────────────────────────────────────────────

class MemoryError(AgentOSError):
    def __init__(
        self,
        message: str,
        memory_type: Optional[str] = None,
        session_id: Optional[str] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        if memory_type:
            details["memory_type"] = memory_type
        if session_id:
            details["session_id"] = session_id
        super().__init__(message, code="MEMORY_ERROR", details=details, **kwargs)


class MemoryQuotaExceededError(MemoryError):
    def __init__(self, memory_type: str, current: int, limit: int, **kwargs):
        super().__init__(f"Memory quota exceeded for {memory_type}: {current}/{limit} chars", memory_type=memory_type, code="MEMORY_QUOTA_EXCEEDED", details={"current_chars": current, "limit_chars": limit}, **kwargs)


class MemoryCorruptionError(MemoryError):
    def __init__(self, message: str, file_path: Optional[str] = None, **kwargs):
        details = kwargs.pop("details", {})
        if file_path:
            details["file_path"] = file_path
        super().__init__(message, code="MEMORY_CORRUPTION", details=details, **kwargs)


# ─── LLM & Provider Errors ────────────────────────────────────────────────────

class LLMError(AgentOSError):
    def __init__(
        self,
        message: str,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        if provider:
            details["provider"] = provider
        if model:
            details["model"] = model
        super().__init__(message, code="LLM_ERROR", details=details, **kwargs)


class LLMRateLimitError(LLMError):
    def __init__(self, provider: str, retry_after: Optional[int] = None, **kwargs):
        details = kwargs.pop("details", {})
        if retry_after:
            details["retry_after_seconds"] = retry_after
        super().__init__(f"Rate limit exceeded for provider: {provider}", provider=provider, code="LLM_RATE_LIMIT", details=details, **kwargs)


class LLMAuthenticationError(LLMError):
    def __init__(self, provider: str, **kwargs):
        super().__init__(f"Authentication failed for provider: {provider}", provider=provider, code="LLM_AUTH_FAILED", **kwargs)


class LLMTimeoutError(LLMError):
    def __init__(self, timeout: int, provider: Optional[str] = None, **kwargs):
        super().__init__(f"LLM request timed out after {timeout} seconds", provider=provider, code="LLM_TIMEOUT", details={"timeout_seconds": timeout}, **kwargs)


# ─── Security & Validation Errors ─────────────────────────────────────────────

class SecurityError(AgentOSError):
    def __init__(
        self,
        message: str,
        violation_type: str,
        details: Optional[Dict[str, Any]] = None,
        **kwargs,
    ):
        super().__init__(message, code="SECURITY_VIOLATION", details=details or {"violation_type": violation_type}, **kwargs)


class PromptInjectionError(SecurityError):
    def __init__(self, matched_pattern: str, **kwargs):
        super().__init__(f"Prompt injection detected: {matched_pattern}", violation_type="prompt_injection", details={"pattern": matched_pattern}, **kwargs)


class PathTraversalError(SecurityError):
    def __init__(self, attempted_path: str, **kwargs):
        super().__init__(f"Path traversal attempt blocked: {attempted_path}", violation_type="path_traversal", details={"attempted_path": attempted_path}, **kwargs)


class CommandInjectionError(SecurityError):
    def __init__(self, command: str, **kwargs):
        super().__init__(f"Command injection attempt blocked", violation_type="command_injection", details={"command": command[:200]}, **kwargs)


# ─── Auth & Authorization Errors ──────────────────────────────────────────────

class AuthError(AgentOSError):
    def __init__(
        self,
        message: str,
        user_id: Optional[str] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        if user_id:
            details["user_id"] = user_id
        super().__init__(message, code="AUTH_ERROR", details=details, **kwargs)


class AuthenticationError(AuthError):
    def __init__(self, message: str = "Invalid or expired credentials", **kwargs):
        super().__init__(message, code="AUTHENTICATION_FAILED", **kwargs)


class AuthorizationError(AuthError):
    def __init__(
        self,
        message: str = "Insufficient permissions",
        required_roles: Optional[List[str]] = None,
        user_role: Optional[str] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        if required_roles:
            details["required_roles"] = required_roles
        if user_role:
            details["user_role"] = user_role
        super().__init__(message, code="AUTHORIZATION_FAILED", details=details, **kwargs)


class TokenExpiredError(AuthError):
    def __init__(self, **kwargs):
        super().__init__("Token has expired", code="TOKEN_EXPIRED", **kwargs)


# ─── Rate Limiting Errors ─────────────────────────────────────────────────────

class RateLimitError(AgentOSError):
    def __init__(
        self,
        message: str = "Rate limit exceeded",
        limit: int = 0,
        window_seconds: int = 60,
        retry_after: Optional[int] = None,
        **kwargs,
    ):
        details = kwargs.pop("details", {})
        details.update({"limit": limit, "window_seconds": window_seconds, "retry_after_seconds": retry_after})
        super().__init__(message, code="RATE_LIMIT_EXCEEDED", details=details, **kwargs)


# ─── Utility Functions ────────────────────────────────────────────────────────

def wrap_exception(
    exc: Exception,
    default_code: str = "INTERNAL_ERROR",
    context: Optional[Dict[str, Any]] = None,
) -> AgentOSError:
    if isinstance(exc, AgentOSError):
        if context:
            exc.details.update(context)
        return exc
    return AgentOSError(str(exc), code=default_code, details={"original_type": type(exc).__name__, "original_message": str(exc), **(context or {})})


def is_retryable_error(exc: Exception) -> bool:
    retryable_codes = {"LLM_RATE_LIMIT", "LLM_TIMEOUT", "DATABASE_ERROR", "CONNECTION_POOL_ERROR", "WORKFLOW_CANCELLED", "RATE_LIMIT_EXCEEDED"}
    if isinstance(exc, AgentOSError):
        return exc.code in retryable_codes
    retryable_types = (TimeoutError, ConnectionError, IOError)
    return isinstance(exc, retryable_types)
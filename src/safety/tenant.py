"""
Multi-Tenant Data Isolation and Organization Context Scoping.
Provides:
  - Contextual tenant isolation via contextvars
  - Middleware extracting X-Tenant-ID header and JWT claims
  - Query scoping helper for database operations
"""

import logging
from typing import Optional, Tuple
from contextvars import ContextVar
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.safety.auth import decode_access_token, is_strict_auth_enabled

logger = logging.getLogger(__name__)

# Context variable tracking active tenant ID per request/async task
current_tenant_id: ContextVar[str] = ContextVar("current_tenant_id", default="default")


def get_current_tenant() -> str:
    """Returns the current tenant ID in the active context."""
    return current_tenant_id.get() or "default"


def set_current_tenant(tenant_id: str):
    """Sets the tenant ID in the active context."""
    return current_tenant_id.set(tenant_id or "default")


class TenantIsolationMiddleware:
    """Pure ASGI middleware extracting tenant context from verified JWT claims (with safe dev fallback)."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        headers_dict = {
            k.decode("latin-1").lower(): v.decode("latin-1")
            for k, v in scope.get("headers", [])
        }
        header_tenant = headers_dict.get("x-tenant-id", "").strip()
        auth_header = headers_dict.get("authorization", "")
        token_str = auth_header[7:].strip() if auth_header.startswith("Bearer ") else ""

        payload = decode_access_token(token_str) if token_str else None
        if payload:
            jwt_tenant = str(payload.get("tenant_id") or "default").strip() or "default"
            role = str(payload.get("role") or "developer").strip().lower()
            if header_tenant and header_tenant != jwt_tenant:
                if role == "admin":
                    tenant_id = header_tenant
                else:
                    resp = JSONResponse(
                        status_code=403,
                        content={
                            "error": True,
                            "status_code": 403,
                            "detail": "Tenant mismatch: X-Tenant-ID does not match authenticated token.",
                        },
                    )
                    await resp(scope, receive, send)
                    return
            else:
                tenant_id = jwt_tenant
        else:
            if is_strict_auth_enabled():
                tenant_id = "default"
            else:
                tenant_id = header_tenant or "default"

        token = set_current_tenant(tenant_id)

        async def send_with_tenant_header(message: Message) -> None:
            if message["type"] == "http.response.start":
                raw_headers = list(message.get("headers", []))
                raw_headers.append((b"x-tenant-id", tenant_id.encode("latin-1")))
                message["headers"] = raw_headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_tenant_header)
        finally:
            current_tenant_id.reset(token)


def scoped_tenant_filter(table_name: str, tenant_id: Optional[str] = None) -> Tuple[str, tuple]:
    """Generates SQL WHERE clause and parameter tuple for tenant scoping."""
    active_tenant = tenant_id or get_current_tenant()
    return f" {table_name}.tenant_id = ? ", (active_tenant,)

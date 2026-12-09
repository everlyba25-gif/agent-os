"""Pure ASGI middleware emitting RFC 8594 Deprecation headers on legacy root API routes."""

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.safety.telemetry import telemetry_manager

_NON_LEGACY_PREFIXES = (
    "/api/v1",
    "/auth",
    "/api/auth",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/favicon.ico",
    "/temp",
    "/infographic",
    "/pty",
    "/monitor",
)


class LegacyDeprecationMiddleware:
    """Marks unversioned root routes with RFC 8594 Deprecation and successor Link headers."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "") or "/"
        is_legacy = not any(path == p or path.startswith(p + "/") for p in _NON_LEGACY_PREFIXES)
        if not is_legacy:
            await self.app(scope, receive, send)
            return

        telemetry_manager.increment_counter("legacy_route_hits_total")
        successor = f"/api/v1{path}" if path.startswith("/") else f"/api/v1/{path}"

        async def send_with_deprecation(message: Message) -> None:
            if message["type"] == "http.response.start":
                raw_headers = list(message.get("headers", []))
                raw_headers.extend([
                    (b"deprecation", b"true"),
                    (b"link", f'<{successor}>; rel="successor-version"'.encode("latin-1")),
                ])
                message["headers"] = raw_headers
            await send(message)

        await self.app(scope, receive, send_with_deprecation)

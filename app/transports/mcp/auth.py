"""Authentication bridge for MCP requests using existing API security logic."""

from __future__ import annotations

from contextvars import ContextVar

from fastmcp.exceptions import AuthorizationError as MCPAuthorizationError
from fastmcp.server.auth import AuthContext as MCPAuthContext
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError
from app.core.security.auth import validate_access_token
from app.core.security.dependencies import _expand_effective_roles
from app.core.security.models import AuthContext, anonymous_auth_context

_CURRENT_AUTH_CONTEXT: ContextVar[AuthContext] = ContextVar(
    "mcp_current_auth_context",
    default=anonymous_auth_context(),
)


def get_current_auth_context() -> AuthContext:
    """Return auth context extracted from the current MCP request."""

    return _CURRENT_AUTH_CONTEXT.get()


def _extract_bearer_token(request: Request) -> str:
    authorization = request.headers.get("Authorization", "")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AuthenticationError("Missing bearer token")
    return token.strip()


def _validate_request_auth(request: Request) -> AuthContext:
    settings = get_settings()
    if not settings.require_auth:
        return anonymous_auth_context()

    token = _extract_bearer_token(request)
    return validate_access_token(token, settings)


def require_authenticated_mcp_request(_ctx: MCPAuthContext) -> bool:
    """Server-level check to ensure requests are authenticated when required."""

    settings = get_settings()
    if not settings.require_auth:
        return True

    auth_context = get_current_auth_context()
    if not auth_context.is_authenticated:
        raise MCPAuthorizationError("Authentication required")
    return True


def require_mcp_roles(*required_roles: str):
    """Return a FastMCP auth check that enforces existing application roles."""

    expected_roles = tuple(role for role in required_roles if role)

    def _check(_ctx: MCPAuthContext) -> bool:
        settings = get_settings()
        if not settings.require_auth:
            return True

        auth_context = get_current_auth_context()
        effective_roles = _expand_effective_roles(auth_context.roles)
        missing_roles = [role for role in expected_roles if role not in effective_roles]
        if missing_roles:
            raise MCPAuthorizationError(
                f"Missing required role(s): {', '.join(missing_roles)}"
            )
        return True

    return _check


class EntraBearerMiddleware(BaseHTTPMiddleware):
    """Validate bearer tokens for MCP HTTP requests and store request auth context."""

    async def dispatch(self, request: Request, call_next):
        token = _CURRENT_AUTH_CONTEXT.set(anonymous_auth_context())

        try:
            auth_context = _validate_request_auth(request)
            request.state.client_app_id = auth_context.client_app_id
            request.state.auth_roles = auth_context.roles
            _CURRENT_AUTH_CONTEXT.set(auth_context)
        except AuthenticationError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error": exc.to_dict()},
            )

        try:
            return await call_next(request)
        finally:
            _CURRENT_AUTH_CONTEXT.reset(token)

"""FastMCP server factory for Orders transport."""

from __future__ import annotations

from functools import lru_cache

from fastmcp import FastMCP
from fastmcp.server.middleware import AuthMiddleware

from app.core.config import get_settings
from app.transports.mcp.auth import (
    require_authenticated_mcp_request,
)
from app.transports.mcp.prompts.orders_prompts import register_order_prompts
from app.transports.mcp.resources.orders_resources import register_order_resources
from app.transports.mcp.tools.orders_tools import register_order_tools


@lru_cache(maxsize=1)
def get_mcp_server() -> FastMCP:
    """Return a singleton FastMCP server for Orders capabilities."""

    settings = get_settings()
    mcp = FastMCP(
        name=f"{settings.app_name}-mcp",
        instructions=(
            "Read-only Orders MCP server. Use orders_list and orders_get_by_number "
            "to retrieve order snapshots and details."
        ),
        middleware=[AuthMiddleware(auth=require_authenticated_mcp_request)],
    )

    register_order_tools(mcp)
    register_order_resources(mcp)
    register_order_prompts(mcp)
    return mcp

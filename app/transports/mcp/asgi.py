"""ASGI integration helpers for mounting FastMCP into FastAPI."""

from __future__ import annotations

from functools import lru_cache

from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware

from app.transports.mcp.auth import EntraBearerMiddleware
from app.transports.mcp.server import get_mcp_server


@lru_cache(maxsize=1)
def get_mcp_asgi_app():
    """Return a singleton MCP ASGI app mounted under FastAPI."""

    mcp = get_mcp_server()
    return mcp.http_app(
        path="/",
        middleware=[
            Middleware(
                CORSMiddleware,
                allow_origins=["*"],
                allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
                allow_headers=[
                    "mcp-protocol-version",
                    "mcp-session-id",
                    "Authorization",
                    "Content-Type",
                ],
                expose_headers=["mcp-session-id"],
            ),
            Middleware(EntraBearerMiddleware),
        ],
    )

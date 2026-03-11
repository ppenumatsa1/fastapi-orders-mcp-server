"""Error mapping from application exceptions to MCP protocol exceptions."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TypeVar

from fastmcp.exceptions import ResourceError, ToolError

from app.core.exceptions import AppError

T = TypeVar("T")


async def map_tool_errors(operation: Callable[[], Awaitable[T]]) -> T:
    """Convert AppError exceptions into ToolError for MCP tools."""

    try:
        return await operation()
    except AppError as exc:
        raise ToolError(f"{exc.code}: {exc.message}") from exc


async def map_resource_errors(operation: Callable[[], Awaitable[T]]) -> T:
    """Convert AppError exceptions into ResourceError for MCP resources."""

    try:
        return await operation()
    except AppError as exc:
        raise ResourceError(f"{exc.code}: {exc.message}") from exc

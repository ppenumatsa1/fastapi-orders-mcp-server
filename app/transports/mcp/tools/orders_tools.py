"""Curated Orders MCP tools."""

from __future__ import annotations

from fastmcp import FastMCP

from app.core.database import async_session_factory
from app.core.observability import emit_business_event
from app.modules.orders.service import OrderService
from app.transports.mcp.auth import require_mcp_roles
from app.transports.mcp.errors import map_tool_errors
from app.transports.mcp.mapper import to_order_list_payload, to_order_read_payload

ORDER_READ_ROLE = "Orders.Read"


def register_order_tools(mcp: FastMCP) -> None:
    """Register read-only order tools."""

    @mcp.tool(
        name="orders_list",
        description="List orders with pagination.",
        tags={"orders", "read"},
        auth=require_mcp_roles(ORDER_READ_ROLE),
    )
    async def orders_list(limit: int = 20, offset: int = 0) -> dict[str, object]:
        async def _operation() -> dict[str, object]:
            async with async_session_factory() as session:
                service = OrderService(session)
                payload = await service.list_orders(limit=limit, offset=offset)
                emit_business_event(
                    "mcp.orders_list.completed",
                    {
                        "mcp.component": "tool",
                        "order.action": "list",
                        "order.limit": limit,
                        "order.offset": offset,
                    },
                )
                return to_order_list_payload(payload)

        return await map_tool_errors(_operation)

    @mcp.tool(
        name="orders_get_by_number",
        description="Get a single order by order number.",
        tags={"orders", "read"},
        auth=require_mcp_roles(ORDER_READ_ROLE),
    )
    async def orders_get_by_number(order_number: str) -> dict[str, object]:
        async def _operation() -> dict[str, object]:
            async with async_session_factory() as session:
                service = OrderService(session)
                order = await service.get_order_by_number(order_number)
                emit_business_event(
                    "mcp.orders_get_by_number.completed",
                    {
                        "mcp.component": "tool",
                        "order.action": "get_by_number",
                        "order.number": order_number,
                    },
                )
                return to_order_read_payload(order)

        return await map_tool_errors(_operation)

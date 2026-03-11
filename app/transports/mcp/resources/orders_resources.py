"""Curated Orders MCP resources."""

from __future__ import annotations

import json

from fastmcp import FastMCP

from app.core.database import async_session_factory
from app.core.observability import emit_business_event
from app.modules.orders.service import OrderService
from app.transports.mcp.auth import require_mcp_roles
from app.transports.mcp.errors import map_resource_errors
from app.transports.mcp.mapper import to_order_list_payload, to_order_read_payload

ORDER_READ_ROLE = "Orders.Read"


def register_order_resources(mcp: FastMCP) -> None:
    """Register read-only order resources."""

    @mcp.resource(
        "orders://{order_id}",
        name="order_resource",
        description="Read-only snapshot of an order by ID.",
        tags={"orders", "read"},
        auth=require_mcp_roles(ORDER_READ_ROLE),
    )
    async def order_resource(order_id: int) -> str:
        async def _operation() -> str:
            async with async_session_factory() as session:
                service = OrderService(session)
                order = await service.get_order(order_id)
                emit_business_event(
                    "mcp.order_resource.read",
                    {
                        "mcp.component": "resource",
                        "order.action": "get",
                        "order.id": order_id,
                    },
                )
                return json.dumps(to_order_read_payload(order))

        return await map_resource_errors(_operation)

    @mcp.resource(
        "orders://list/{limit}/{offset}",
        name="orders_list_resource",
        description="Read-only paginated order list.",
        tags={"orders", "read"},
        auth=require_mcp_roles(ORDER_READ_ROLE),
    )
    async def orders_list_resource(limit: int = 20, offset: int = 0) -> str:
        async def _operation() -> str:
            async with async_session_factory() as session:
                service = OrderService(session)
                payload = await service.list_orders(limit=limit, offset=offset)
                emit_business_event(
                    "mcp.orders_list_resource.read",
                    {
                        "mcp.component": "resource",
                        "order.action": "list",
                        "order.limit": limit,
                        "order.offset": offset,
                    },
                )
                return json.dumps(to_order_list_payload(payload))

        return await map_resource_errors(_operation)

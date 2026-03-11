"""Curated Orders MCP prompts."""

from __future__ import annotations

from fastmcp import FastMCP

from app.transports.mcp.auth import require_mcp_roles

ORDER_READ_ROLE = "Orders.Read"


def register_order_prompts(mcp: FastMCP) -> None:
    """Register prompts that guide agents on safe Orders usage."""

    @mcp.prompt(
        name="orders_read_workflow",
        description="Guide for reading orders safely with available MCP components.",
        tags={"orders", "read", "guidance"},
        auth=require_mcp_roles(ORDER_READ_ROLE),
    )
    def orders_read_workflow(objective: str = "inspect orders") -> str:
        return (
            "You are operating against a read-only Orders MCP surface.\n"
            "Use tools/resources in this order:\n"
            "1. Call orders_list (or read orders://list/{limit}/{offset}) "
            "to discover IDs.\n"
            "2. Call orders_get (or read orders://{order_id}) for full order details.\n"
            "3. Never attempt write operations in this server profile.\n"
            f"Current objective: {objective}."
        )

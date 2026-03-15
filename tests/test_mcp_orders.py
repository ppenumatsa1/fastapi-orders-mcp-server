import pytest
from fastmcp.client import Client
from httpx import AsyncClient

from app.core.config import Settings
from app.transports.mcp.server import get_mcp_server


@pytest.mark.asyncio
async def test_mcp_tools_resources_and_prompts(
    client: AsyncClient,
    async_session_factory,
    monkeypatch: pytest.MonkeyPatch,
):
    # Seed data through the HTTP API so MCP reads from the same test DB.
    create_response = await client.post(
        "/api/v1/orders/",
        json={
            "customer_email": "mcp@example.com",
            "currency": "USD",
            "shipping_name": "MCP User",
            "shipping_line1": "100 MCP Ave",
            "shipping_city": "Seattle",
            "shipping_state": "WA",
            "shipping_postal_code": "98101",
            "shipping_country": "US",
            "items": [
                {
                    "sku": "SKU-MCP-1",
                    "product_name": "MCP Widget",
                    "quantity": 1,
                    "unit_price": "19.99",
                }
            ],
        },
    )
    assert create_response.status_code == 201
    order_number = create_response.json()["order_number"]

    # Disable auth checks for in-memory MCP client testing.
    monkeypatch.setattr(
        "app.transports.mcp.auth.get_settings",
        lambda: Settings(REQUIRE_AUTH=False),
    )

    # Ensure MCP components use the fixture-backed SQLite session factory.
    monkeypatch.setattr(
        "app.transports.mcp.tools.orders_tools.async_session_factory",
        async_session_factory,
    )
    monkeypatch.setattr(
        "app.transports.mcp.resources.orders_resources.async_session_factory",
        async_session_factory,
    )

    get_mcp_server.cache_clear()
    mcp_server = get_mcp_server()

    async with Client(mcp_server) as mcp_client:
        tools = await mcp_client.list_tools()
        tool_names = {tool.name for tool in tools}
        assert "orders_list" in tool_names
        assert "orders_get_by_number" in tool_names

        list_result = await mcp_client.call_tool(
            "orders_list",
            {"limit": 10, "offset": 0},
        )
        assert list_result.is_error is False
        assert list_result.data["total"] >= 1

        get_result = await mcp_client.call_tool(
            "orders_get_by_number",
            {"order_number": order_number},
        )
        assert get_result.is_error is False
        assert get_result.data["order_number"] == order_number

        resource_templates = await mcp_client.list_resource_templates()
        resource_names = {resource.name for resource in resource_templates}
        assert "order_by_number_resource" in resource_names
        assert "orders_list_resource" in resource_names

        order_resource = await mcp_client.read_resource(
            f"orders://number/{order_number}"
        )
        assert order_resource

        prompts = await mcp_client.list_prompts()
        prompt_names = {prompt.name for prompt in prompts}
        assert "orders_read_workflow" in prompt_names

        prompt_result = await mcp_client.get_prompt(
            "orders_read_workflow",
            arguments={"objective": "inspect open orders"},
        )
        assert prompt_result.messages

"""Schema mappers between MCP payloads and order module contracts."""

from __future__ import annotations

from app.modules.orders.schemas import OrderCreate, OrderListResponse, OrderRead


def to_order_create(payload: dict[str, object]) -> OrderCreate:
    """Map MCP payload dictionaries to module create schema."""

    return OrderCreate.model_validate(payload)


def to_order_read_payload(order: OrderRead) -> dict[str, object]:
    """Serialize module order DTO for MCP responses."""

    return order.model_dump(mode="json")


def to_order_list_payload(payload: dict[str, object]) -> dict[str, object]:
    """Serialize list response payload for MCP responses."""

    response = OrderListResponse.model_validate(payload)
    return response.model_dump(mode="json")

"""Application service encapsulating realistic order workflows."""

from __future__ import annotations

from time import perf_counter
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, NotFoundError
from app.core.logging.logger import get_logger
from app.core.observability import emit_business_event, record_order_operation_metric
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import OrderCreate, OrderRead, OrderUpdate

logger = get_logger(__name__)

_LOCKED_STATUSES = {"shipped", "delivered"}


class OrderService:
    def __init__(self, session: AsyncSession):
        self.repository = OrderRepository(session)

    def _generate_order_number(self) -> str:
        return f"ORD-{uuid4().hex[:8].upper()}"

    async def list_orders(self, limit: int, offset: int):
        started = perf_counter()
        orders = await self.repository.list(limit=limit, offset=offset)
        total = await self.repository.count()
        duration_ms = (perf_counter() - started) * 1000
        record_order_operation_metric(
            action="list", outcome="success", duration_ms=duration_ms
        )
        emit_business_event(
            "order.list.completed",
            {
                "order.action": "list",
                "order.returned": len(orders),
                "order.total": total,
            },
        )
        return {
            "items": [OrderRead.model_validate(order) for order in orders],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    async def get_order(self, order_id: int) -> OrderRead:
        started = perf_counter()
        order = await self.repository.get(order_id)
        if not order:
            duration_ms = (perf_counter() - started) * 1000
            record_order_operation_metric(
                action="get", outcome="not_found", duration_ms=duration_ms
            )
            emit_business_event(
                "order.get.not_found",
                {"order.action": "get", "order.id": order_id},
            )
            raise NotFoundError("Order not found")

        duration_ms = (perf_counter() - started) * 1000
        record_order_operation_metric(
            action="get", outcome="success", duration_ms=duration_ms
        )
        emit_business_event(
            "order.get.completed",
            {"order.action": "get", "order.id": order_id},
        )
        return OrderRead.model_validate(order)

    async def get_order_by_number(self, order_number: str) -> OrderRead:
        normalized_order_number = order_number.strip().upper()
        started = perf_counter()
        order = await self.repository.get_by_order_number(normalized_order_number)
        if not order:
            duration_ms = (perf_counter() - started) * 1000
            record_order_operation_metric(
                action="get_by_number", outcome="not_found", duration_ms=duration_ms
            )
            emit_business_event(
                "order.get_by_number.not_found",
                {
                    "order.action": "get_by_number",
                    "order.number": normalized_order_number,
                },
            )
            raise NotFoundError("Order not found")

        duration_ms = (perf_counter() - started) * 1000
        record_order_operation_metric(
            action="get_by_number", outcome="success", duration_ms=duration_ms
        )
        emit_business_event(
            "order.get_by_number.completed",
            {
                "order.action": "get_by_number",
                "order.number": normalized_order_number,
            },
        )
        return OrderRead.model_validate(order)

    async def create_order(self, payload: OrderCreate) -> OrderRead:
        started = perf_counter()
        order = await self.repository.create(
            payload=payload,
            order_number=self._generate_order_number(),
        )
        duration_ms = (perf_counter() - started) * 1000
        record_order_operation_metric(
            action="create", outcome="success", duration_ms=duration_ms
        )
        emit_business_event(
            "order.create.completed",
            {"order.action": "create", "order.id": order.id},
        )
        return OrderRead.model_validate(order)

    async def update_order(self, order_id: int, payload: OrderUpdate) -> OrderRead:
        started = perf_counter()
        order = await self.repository.get(order_id)
        if not order:
            duration_ms = (perf_counter() - started) * 1000
            record_order_operation_metric(
                action="update", outcome="not_found", duration_ms=duration_ms
            )
            emit_business_event(
                "order.update.not_found",
                {"order.action": "update", "order.id": order_id},
            )
            raise NotFoundError("Order not found")

        mutable_fields = set(payload.model_dump(exclude_unset=True).keys()) - {"notes"}
        if order.status in _LOCKED_STATUSES and mutable_fields:
            raise BadRequestError("Shipped or delivered orders can only update notes")

        updated = await self.repository.update(order, payload)
        duration_ms = (perf_counter() - started) * 1000
        record_order_operation_metric(
            action="update", outcome="success", duration_ms=duration_ms
        )
        emit_business_event(
            "order.update.completed",
            {"order.action": "update", "order.id": order_id},
        )
        return OrderRead.model_validate(updated)

    async def delete_order(self, order_id: int) -> None:
        started = perf_counter()
        order = await self.repository.get(order_id)
        if not order:
            duration_ms = (perf_counter() - started) * 1000
            record_order_operation_metric(
                action="delete", outcome="not_found", duration_ms=duration_ms
            )
            emit_business_event(
                "order.delete.not_found",
                {"order.action": "delete", "order.id": order_id},
            )
            raise NotFoundError("Order not found")

        await self.repository.delete(order)
        duration_ms = (perf_counter() - started) * 1000
        record_order_operation_metric(
            action="delete", outcome="success", duration_ms=duration_ms
        )
        emit_business_event(
            "order.delete.completed",
            {"order.action": "delete", "order.id": order_id},
        )

"""Repository for realistic order persistence operations."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, PersistenceError
from app.core.logging.logger import get_logger
from app.modules.orders.model import Order, OrderItem
from app.modules.orders.schemas import OrderCreate, OrderItemCreate, OrderUpdate

logger = get_logger(__name__)

_MONEY_QUANT = Decimal("0.01")


class OrderRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, limit: int, offset: int) -> Sequence[Order]:
        stmt = (
            select(Order)
            .options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count(self) -> int:
        stmt = select(func.count(Order.id))
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def get(self, order_id: int) -> Order | None:
        stmt = (
            select(Order).where(Order.id == order_id).options(selectinload(Order.items))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_order_number(self, order_number: str) -> Order | None:
        stmt = (
            select(Order)
            .where(Order.order_number == order_number)
            .options(selectinload(Order.items))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    def _money(self, value: Decimal) -> Decimal:
        return value.quantize(_MONEY_QUANT)

    def _line_total(self, item: OrderItemCreate) -> Decimal:
        return self._money(Decimal(item.quantity) * item.unit_price)

    def _build_items(self, payload_items: list[OrderItemCreate]) -> list[OrderItem]:
        return [
            OrderItem(
                sku=item.sku,
                product_name=item.product_name,
                quantity=item.quantity,
                unit_price=self._money(item.unit_price),
                line_total=self._line_total(item),
            )
            for item in payload_items
        ]

    def _calculate_totals(
        self,
        payload_items: list[OrderItemCreate],
        tax_amount: Decimal,
        shipping_amount: Decimal,
        discount_amount: Decimal,
    ) -> tuple[Decimal, Decimal]:
        subtotal = self._money(
            sum((self._line_total(i) for i in payload_items), Decimal("0"))
        )
        total = self._money(subtotal + tax_amount + shipping_amount - discount_amount)
        return subtotal, total

    async def create(self, payload: OrderCreate, order_number: str) -> Order:
        tax_amount = self._money(payload.tax_amount)
        shipping_amount = self._money(payload.shipping_amount)
        discount_amount = self._money(payload.discount_amount)
        subtotal, total = self._calculate_totals(
            payload.items,
            tax_amount=tax_amount,
            shipping_amount=shipping_amount,
            discount_amount=discount_amount,
        )

        order = Order(
            order_number=order_number,
            customer_email=str(payload.customer_email),
            status="pending",
            currency=payload.currency,
            subtotal_amount=subtotal,
            tax_amount=tax_amount,
            shipping_amount=shipping_amount,
            discount_amount=discount_amount,
            total_amount=total,
            shipping_name=payload.shipping_name,
            shipping_line1=payload.shipping_line1,
            shipping_line2=payload.shipping_line2,
            shipping_city=payload.shipping_city,
            shipping_state=payload.shipping_state,
            shipping_postal_code=payload.shipping_postal_code,
            shipping_country=payload.shipping_country,
            notes=payload.notes,
            placed_at=datetime.now(UTC),
            items=self._build_items(payload.items),
        )

        self.session.add(order)
        try:
            await self.session.commit()
            await self.session.refresh(order)
            await self.session.refresh(order, attribute_names=["items"])
        except IntegrityError as exc:
            await self.session.rollback()
            raise ConflictError("Order create conflict", cause=exc) from exc
        except SQLAlchemyError as exc:
            await self.session.rollback()
            raise PersistenceError("Failed to create order", cause=exc) from exc

        return order

    async def update(self, order: Order, payload: OrderUpdate) -> Order:
        update_data = payload.model_dump(exclude_unset=True)

        if "customer_email" in update_data:
            order.customer_email = str(update_data["customer_email"])
        if "status" in update_data and update_data["status"] is not None:
            order.status = update_data["status"].value
        if "currency" in update_data and update_data["currency"] is not None:
            order.currency = update_data["currency"]

        scalar_fields = [
            "shipping_name",
            "shipping_line1",
            "shipping_line2",
            "shipping_city",
            "shipping_state",
            "shipping_postal_code",
            "shipping_country",
            "notes",
        ]
        for field in scalar_fields:
            if field in update_data:
                setattr(order, field, update_data[field])

        if "tax_amount" in update_data:
            order.tax_amount = self._money(update_data["tax_amount"])
        if "shipping_amount" in update_data:
            order.shipping_amount = self._money(update_data["shipping_amount"])
        if "discount_amount" in update_data:
            order.discount_amount = self._money(update_data["discount_amount"])

        if "items" in update_data and update_data["items"] is not None:
            order.items.clear()
            order.items.extend(self._build_items(payload.items or []))

        item_payloads = [
            OrderItemCreate(
                sku=item.sku,
                product_name=item.product_name,
                quantity=item.quantity,
                unit_price=Decimal(item.unit_price),
            )
            for item in order.items
        ]
        subtotal, total = self._calculate_totals(
            item_payloads,
            tax_amount=Decimal(order.tax_amount),
            shipping_amount=Decimal(order.shipping_amount),
            discount_amount=Decimal(order.discount_amount),
        )
        order.subtotal_amount = subtotal
        order.total_amount = total

        self.session.add(order)
        try:
            await self.session.commit()
            await self.session.refresh(order)
            await self.session.refresh(order, attribute_names=["items"])
        except IntegrityError as exc:
            await self.session.rollback()
            raise ConflictError("Order update conflict", cause=exc) from exc
        except SQLAlchemyError as exc:
            await self.session.rollback()
            raise PersistenceError("Failed to update order", cause=exc) from exc

        return order

    async def delete(self, order: Order) -> None:
        await self.session.delete(order)
        try:
            await self.session.commit()
        except SQLAlchemyError as exc:
            await self.session.rollback()
            raise PersistenceError("Failed to delete order", cause=exc) from exc

#!/usr/bin/env python3
"""Seed baseline realistic order data for local development."""
from __future__ import annotations

import asyncio
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sqlalchemy import select  # noqa: E402

from app.core.database import async_session_factory  # noqa: E402
from app.modules.orders.model import Order, OrderItem  # noqa: E402

SAMPLE_ORDERS = (
    {
        "order_number": "ORD-SEED-0001",
        "customer_email": "alice@example.com",
        "status": "confirmed",
        "currency": "USD",
        "subtotal_amount": "49.98",
        "tax_amount": "4.00",
        "shipping_amount": "5.00",
        "discount_amount": "0.00",
        "total_amount": "58.98",
        "shipping_name": "Alice Doe",
        "shipping_line1": "100 Main St",
        "shipping_line2": None,
        "shipping_city": "Seattle",
        "shipping_state": "WA",
        "shipping_postal_code": "98101",
        "shipping_country": "US",
        "notes": "Leave at front desk",
        "placed_at": datetime.now(UTC),
        "items": [
            {
                "sku": "SKU-COFFEE-1",
                "product_name": "Coffee Beans",
                "quantity": 2,
                "unit_price": "24.99",
                "line_total": "49.98",
            },
        ],
    },
    {
        "order_number": "ORD-SEED-0002",
        "customer_email": "bob@example.com",
        "status": "pending",
        "currency": "USD",
        "subtotal_amount": "80.00",
        "tax_amount": "6.40",
        "shipping_amount": "0.00",
        "discount_amount": "5.00",
        "total_amount": "81.40",
        "shipping_name": "Bob Smith",
        "shipping_line1": "200 Pine Ave",
        "shipping_line2": "Apt 8",
        "shipping_city": "Portland",
        "shipping_state": "OR",
        "shipping_postal_code": "97201",
        "shipping_country": "US",
        "notes": None,
        "placed_at": datetime.now(UTC),
        "items": [
            {
                "sku": "SKU-MUG-2",
                "product_name": "Travel Mug",
                "quantity": 2,
                "unit_price": "20.00",
                "line_total": "40.00",
            },
            {
                "sku": "SKU-GRINDER-1",
                "product_name": "Hand Grinder",
                "quantity": 1,
                "unit_price": "40.00",
                "line_total": "40.00",
            },
        ],
    },
)


async def seed() -> None:
    async with async_session_factory() as session:
        created = 0
        for payload in SAMPLE_ORDERS:
            entry = dict(payload)
            stmt = select(Order).where(Order.order_number == entry["order_number"])
            result = await session.execute(stmt)
            record = result.scalars().one_or_none()
            if record:
                continue

            items = entry.pop("items")
            order = Order(**entry)
            order.items = [OrderItem(**item) for item in items]
            session.add(order)
            created += 1

        if created == 0:
            print("Sample orders already seeded; nothing to do.")
            return

        await session.commit()
        print(f"Seeded {created} orders.")


def main() -> None:
    asyncio.run(seed())


if __name__ == "__main__":
    main()

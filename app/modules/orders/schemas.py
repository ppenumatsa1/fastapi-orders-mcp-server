"""Internal module schemas for realistic order resources."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class OrderStatus(str, Enum):
    pending = "pending"
    confirmed = "confirmed"
    paid = "paid"
    shipped = "shipped"
    delivered = "delivered"
    cancelled = "cancelled"


class OrderItemCreate(BaseModel):
    sku: str = Field(..., max_length=64)
    product_name: str = Field(..., max_length=255)
    quantity: int = Field(..., ge=1)
    unit_price: Decimal = Field(..., ge=0)

    @model_validator(mode="after")
    def normalize_text(self) -> OrderItemCreate:
        self.sku = self.sku.strip()
        self.product_name = self.product_name.strip()
        if not self.sku:
            raise ValueError("sku must not be empty")
        if not self.product_name:
            raise ValueError("product_name must not be empty")
        return self


class OrderItemRead(OrderItemCreate):
    id: int
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderCreate(BaseModel):
    customer_email: EmailStr
    currency: str = Field(default="USD", min_length=3, max_length=3)
    tax_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    shipping_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0)

    shipping_name: str = Field(..., max_length=255)
    shipping_line1: str = Field(..., max_length=255)
    shipping_line2: str | None = Field(None, max_length=255)
    shipping_city: str = Field(..., max_length=100)
    shipping_state: str = Field(..., max_length=100)
    shipping_postal_code: str = Field(..., max_length=20)
    shipping_country: str = Field(..., max_length=100)

    notes: str | None = Field(None, max_length=1024)
    items: list[OrderItemCreate] = Field(..., min_length=1)

    @model_validator(mode="after")
    def normalize_text(self) -> OrderCreate:
        self.currency = self.currency.strip().upper()
        self.shipping_name = self.shipping_name.strip()
        self.shipping_line1 = self.shipping_line1.strip()
        self.shipping_city = self.shipping_city.strip()
        self.shipping_state = self.shipping_state.strip()
        self.shipping_postal_code = self.shipping_postal_code.strip()
        self.shipping_country = self.shipping_country.strip()

        if self.shipping_line2 is not None:
            self.shipping_line2 = self.shipping_line2.strip()
        if self.notes is not None:
            self.notes = self.notes.strip()

        if not self.shipping_name or not self.shipping_line1:
            raise ValueError("shipping fields must not be empty")
        return self


class OrderUpdate(BaseModel):
    customer_email: EmailStr | None = None
    status: OrderStatus | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    tax_amount: Decimal | None = Field(default=None, ge=0)
    shipping_amount: Decimal | None = Field(default=None, ge=0)
    discount_amount: Decimal | None = Field(default=None, ge=0)

    shipping_name: str | None = Field(default=None, max_length=255)
    shipping_line1: str | None = Field(default=None, max_length=255)
    shipping_line2: str | None = Field(default=None, max_length=255)
    shipping_city: str | None = Field(default=None, max_length=100)
    shipping_state: str | None = Field(default=None, max_length=100)
    shipping_postal_code: str | None = Field(default=None, max_length=20)
    shipping_country: str | None = Field(default=None, max_length=100)

    notes: str | None = Field(default=None, max_length=1024)
    items: list[OrderItemCreate] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def normalize_text(self) -> OrderUpdate:
        if self.currency is not None:
            self.currency = self.currency.strip().upper()

        for field in [
            "shipping_name",
            "shipping_line1",
            "shipping_line2",
            "shipping_city",
            "shipping_state",
            "shipping_postal_code",
            "shipping_country",
            "notes",
        ]:
            value = getattr(self, field)
            if value is not None:
                value = value.strip()
                setattr(self, field, value)
        return self


class OrderRead(BaseModel):
    id: int
    order_number: str
    customer_email: EmailStr
    status: OrderStatus
    currency: str
    subtotal_amount: Decimal
    tax_amount: Decimal
    shipping_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal

    shipping_name: str
    shipping_line1: str
    shipping_line2: str | None
    shipping_city: str
    shipping_state: str
    shipping_postal_code: str
    shipping_country: str

    notes: str | None
    placed_at: datetime
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead]

    model_config = ConfigDict(from_attributes=True)


class OrderListResponse(BaseModel):
    items: list[OrderRead]
    total: int
    limit: int
    offset: int

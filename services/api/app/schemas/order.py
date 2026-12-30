from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import OrderStatus
from app.schemas.task import TaskOut


class OrderItemCreate(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate]
    delivery_method: str = "pickup"
    payment_plan: str = "pix_full"
    shipping_address: str | None = None


class OrderItemOut(BaseModel):
    id: str
    product_id: str
    quantity: int
    unit_price_cents: int
    name_snapshot: str
    currency: str = "BRL"

    model_config = ConfigDict(from_attributes=True)


class ScheduleOut(BaseModel):
    id: str
    tasks: list[TaskOut]

    model_config = ConfigDict(from_attributes=True)


class OrderSummary(BaseModel):
    id: str
    business_id: str | None = None
    status: OrderStatus
    total_cents: int
    currency: str = "BRL"
    delivery_method: str
    payment_plan: str
    shipping_address: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OrderOut(OrderSummary):
    user_id: str
    items: list[OrderItemOut]
    schedule: ScheduleOut | None


class OrderStatusUpdate(BaseModel):
    status: OrderStatus

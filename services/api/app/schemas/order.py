from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import OrderStatus
from app.schemas.delivery import DeliveryOut
from app.schemas.service_scheduling import ServiceAppointmentOut
from app.schemas.task import TaskOut


class OrderItemCreate(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate]
    delivery_method: str = "pickup"
    payment_plan: str = "pix_full"
    shipping_address: str | None = None
    appointment_start_at: datetime | None = None

    @field_validator("appointment_start_at")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.utcoffset() is None:
            raise ValueError("Informe o horário do agendamento com fuso explícito")
        return value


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
    appointment: ServiceAppointmentOut | None = None
    delivery: DeliveryOut | None = None

    model_config = ConfigDict(from_attributes=True)


class OrderOut(OrderSummary):
    user_id: str
    items: list[OrderItemOut]
    schedule: ScheduleOut | None


class OrderStatusUpdate(BaseModel):
    status: OrderStatus

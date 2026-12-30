from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import DeliveryStatus


class DeliveryAssignIn(BaseModel):
    courier_user_id: str = Field(min_length=36, max_length=36)


class DeliveryStatusUpdateIn(BaseModel):
    status: DeliveryStatus
    note: str | None = Field(default=None, max_length=500)


class DeliveryLocationUpdateIn(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_meters: float = Field(ge=0, le=10000)
    consent_confirmed: bool


class DeliveryEventOut(BaseModel):
    id: str
    status: DeliveryStatus
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DeliveryOut(BaseModel):
    id: str
    order_id: str
    business_id: str
    courier_user_id: str | None
    status: DeliveryStatus
    current_latitude: float | None
    current_longitude: float | None
    location_accuracy_meters: float | None
    location_updated_at: datetime | None
    dispatched_at: datetime | None = None
    distance_km: float | None = None
    fee_cents: int = 0
    eta_minutes: int | None = None
    route_geometry: str | None = None
    routing_source: str = "pending"
    events: list[DeliveryEventOut]

    model_config = ConfigDict(from_attributes=True)


class CourierDeliveryOut(DeliveryOut):
    shipping_address: str
    business_name: str

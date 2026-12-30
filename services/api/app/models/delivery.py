from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import UTCDateTime
from app.models.enums import DeliveryStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Delivery(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "deliveries"
    __table_args__ = (
        UniqueConstraint("order_id", name="uq_delivery_order"),
        CheckConstraint(
            "current_latitude IS NULL OR current_latitude BETWEEN -90 AND 90",
            name="ck_delivery_latitude_range",
        ),
        CheckConstraint(
            "current_longitude IS NULL OR current_longitude BETWEEN -180 AND 180",
            name="ck_delivery_longitude_range",
        ),
        CheckConstraint(
            "location_accuracy_meters IS NULL OR location_accuracy_meters >= 0",
            name="ck_delivery_accuracy_nonnegative",
        ),
        Index("ix_deliveries_courier_status", "courier_user_id", "status"),
    )

    order_id: Mapped[str] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )
    business_id: Mapped[str] = mapped_column(
        ForeignKey("businesses.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    courier_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    status: Mapped[DeliveryStatus] = mapped_column(
        Enum(
            DeliveryStatus,
            name="delivery_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        default=DeliveryStatus.REQUESTED,
        nullable=False,
    )
    current_latitude: Mapped[float | None] = mapped_column(Float)
    current_longitude: Mapped[float | None] = mapped_column(Float)
    location_accuracy_meters: Mapped[float | None] = mapped_column(Float)
    location_updated_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    location_consent_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    dispatched_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    distance_km: Mapped[float | None] = mapped_column(Float)
    fee_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    eta_minutes: Mapped[int | None] = mapped_column(Integer)
    route_geometry: Mapped[str | None] = mapped_column(Text)
    routing_source: Mapped[str] = mapped_column(
        String(30), default="pending", nullable=False
    )

    order = relationship("Order", back_populates="delivery")
    business = relationship("Business")
    courier = relationship("User", foreign_keys=[courier_user_id])
    events = relationship(
        "DeliveryEvent",
        back_populates="delivery",
        cascade="all, delete-orphan",
        order_by="DeliveryEvent.created_at",
    )


class DeliveryEvent(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "delivery_events"
    __table_args__ = (
        Index("ix_delivery_events_delivery_created", "delivery_id", "created_at"),
    )

    delivery_id: Mapped[str] = mapped_column(
        ForeignKey("deliveries.id", ondelete="CASCADE"), nullable=False
    )
    actor_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    status: Mapped[DeliveryStatus] = mapped_column(
        Enum(
            DeliveryStatus,
            name="delivery_event_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        nullable=False,
    )
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)

    delivery = relationship("Delivery", back_populates="events")
    actor = relationship("User", foreign_keys=[actor_user_id])

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Enum, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import UTCDateTime
from app.models.enums import OrderStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Order(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "idempotency_key", name="uq_order_user_idempotency"
        ),
    )

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    business_id: Mapped[str | None] = mapped_column(
        ForeignKey("businesses.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[OrderStatus] = mapped_column(
        Enum(
            OrderStatus, name="order_status", native_enum=False, create_constraint=True
        ),
        default=OrderStatus.CREATED,
        nullable=False,
    )
    total_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="BRL", nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(120))
    request_fingerprint: Mapped[str | None] = mapped_column(String(64))
    reservation_expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    delivery_method: Mapped[str] = mapped_column(
        String(20), default="pickup", nullable=False
    )
    payment_plan: Mapped[str] = mapped_column(
        String(30), default="pix_full", nullable=False
    )
    shipping_address: Mapped[str | None] = mapped_column(String(255))
    shipping_latitude: Mapped[float | None] = mapped_column(Float)
    shipping_longitude: Mapped[float | None] = mapped_column(Float)

    user = relationship("User", back_populates="orders")
    items = relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )
    schedule = relationship(
        "Schedule", back_populates="order", uselist=False, cascade="all, delete-orphan"
    )
    appointment = relationship(
        "ServiceAppointment",
        back_populates="order",
        uselist=False,
        cascade="all, delete-orphan",
    )
    delivery = relationship(
        "Delivery", back_populates="order", uselist=False, cascade="all, delete-orphan"
    )

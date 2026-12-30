from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import UTCDateTime
from app.models.enums import ServiceAppointmentStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class ServiceAppointment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "service_appointments"
    __table_args__ = (
        CheckConstraint("starts_at < ends_at", name="ck_service_appointment_range"),
        Index("ix_service_appointments_business_start", "business_id", "starts_at"),
    )

    business_id: Mapped[str] = mapped_column(
        ForeignKey("businesses.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    order_id: Mapped[str] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="RESTRICT"), nullable=False
    )
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[ServiceAppointmentStatus] = mapped_column(
        Enum(
            ServiceAppointmentStatus,
            name="service_appointment_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda values: [value.value for value in values],
        ),
        default=ServiceAppointmentStatus.PENDING_PAYMENT,
        nullable=False,
    )

    business = relationship("Business", back_populates="service_appointments")
    order = relationship("Order", back_populates="appointment")
    product = relationship("Product")
    slot_claims = relationship(
        "ServiceAppointmentSlot",
        back_populates="appointment",
        cascade="all, delete-orphan",
    )


class ServiceAppointmentSlot(Base, UUIDPrimaryKeyMixin):
    """Quarter-hour claims make overlapping reservations conflict at the DB layer."""

    __tablename__ = "service_appointment_slots"
    __table_args__ = (
        UniqueConstraint(
            "business_id", "starts_at", name="uq_service_slot_business_start"
        ),
        Index("ix_service_appointment_slots_appointment", "appointment_id"),
    )

    business_id: Mapped[str] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    appointment_id: Mapped[str] = mapped_column(
        ForeignKey("service_appointments.id", ondelete="CASCADE"), nullable=False
    )
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)

    appointment = relationship("ServiceAppointment", back_populates="slot_claims")

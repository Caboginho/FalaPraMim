from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import Enum, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import UTCDateTime
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class BusinessRole(StrEnum):
    OWNER = "owner"
    MANAGER = "manager"
    WORKER = "worker"
    COURIER = "courier"
    FINANCE = "finance"


class MembershipStatus(StrEnum):
    INVITED = "invited"
    ACTIVE = "active"
    SUSPENDED = "suspended"


class Business(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "businesses"

    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    public_name: Mapped[str] = mapped_column(String(255), nullable=False)
    legal_name: Mapped[str | None] = mapped_column(String(255))
    tax_country: Mapped[str] = mapped_column(String(2), default="BR", nullable=False)
    timezone: Mapped[str] = mapped_column(
        String(64), default="America/Bahia", nullable=False
    )
    default_currency: Mapped[str] = mapped_column(
        String(3), default="BRL", nullable=False
    )
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    delivery_base_cents: Mapped[int] = mapped_column(
        Integer, default=500, nullable=False
    )
    delivery_per_km_cents: Mapped[int] = mapped_column(
        Integer, default=200, nullable=False
    )
    delivery_road_factor: Mapped[float] = mapped_column(
        Float, default=1.3, nullable=False
    )
    delivery_average_speed_kmh: Mapped[float] = mapped_column(
        Float, default=25, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    created_by_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    legacy_admin_profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("admin_profiles.id", ondelete="SET NULL"), unique=True
    )

    members = relationship(
        "BusinessMember", back_populates="business", cascade="all, delete-orphan"
    )
    products = relationship("Product", back_populates="business")
    service_hours = relationship(
        "ServiceHours", back_populates="business", cascade="all, delete-orphan"
    )
    service_appointments = relationship("ServiceAppointment", back_populates="business")


class BusinessMember(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "business_members"
    __table_args__ = (
        UniqueConstraint("business_id", "user_id", name="uq_business_member_user"),
    )

    business_id: Mapped[str] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[BusinessRole] = mapped_column(
        Enum(
            BusinessRole,
            name="business_role",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda role_enum: [role.value for role in role_enum],
        ),
        default=BusinessRole.WORKER,
        nullable=False,
    )
    status: Mapped[MembershipStatus] = mapped_column(
        Enum(
            MembershipStatus,
            name="membership_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda status_enum: [
                status.value for status in status_enum
            ],
        ),
        default=MembershipStatus.INVITED,
        nullable=False,
    )
    invited_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    accepted_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    business = relationship("Business", back_populates="members")
    user = relationship(
        "User", foreign_keys=[user_id], back_populates="business_members"
    )
    invited_by = relationship("User", foreign_keys=[invited_by_user_id])

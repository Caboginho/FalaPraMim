from __future__ import annotations

from sqlalchemy import Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import PurchaseStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Purchase(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "purchases"

    owner_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    supplier_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("suppliers.id")
    )
    supplier_name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[PurchaseStatus] = mapped_column(
        Enum(
            PurchaseStatus,
            name="purchase_status",
            native_enum=False,
            create_constraint=True,
        ),
        default=PurchaseStatus.REQUESTED,
        nullable=False,
    )
    total_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    items = relationship(
        "PurchaseItem", back_populates="purchase", cascade="all, delete-orphan"
    )
    supplier = relationship("Supplier", back_populates="purchases")
    attachments = relationship(
        "PurchaseAttachment", back_populates="purchase", cascade="all, delete-orphan"
    )

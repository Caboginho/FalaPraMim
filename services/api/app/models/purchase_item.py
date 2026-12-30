from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import UUIDPrimaryKeyMixin


class PurchaseItem(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "purchase_items"

    purchase_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("purchases.id"), nullable=False
    )
    raw_material_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_materials.id"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost_cents: Mapped[int] = mapped_column(Integer, nullable=False)

    purchase = relationship("Purchase", back_populates="items")
    raw_material = relationship("RawMaterial", back_populates="purchase_items")

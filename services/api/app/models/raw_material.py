from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class RawMaterial(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "raw_materials"

    owner_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    supplier_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("suppliers.id")
    )
    source_product_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("products.id")
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    stock_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    min_stock_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cost_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    purchase_items = relationship("PurchaseItem", back_populates="raw_material")
    supplier = relationship("Supplier", back_populates="raw_materials")
    source_product = relationship("Product")
    product_ingredients = relationship(
        "ProductIngredient", back_populates="raw_material"
    )

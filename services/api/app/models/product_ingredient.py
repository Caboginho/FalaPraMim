from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import UUIDPrimaryKeyMixin


class ProductIngredient(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "product_ingredients"

    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id"), nullable=False
    )
    raw_material_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_materials.id"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)

    product = relationship("Product", back_populates="ingredients")
    raw_material = relationship("RawMaterial", back_populates="product_ingredients")

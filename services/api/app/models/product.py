from __future__ import annotations

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ProductKind
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Product(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint(
            "(upper(kind) = 'SERVICE' AND duration_minutes BETWEEN 15 AND 480 "
            "AND duration_minutes % 15 = 0) OR "
            "(upper(kind) != 'SERVICE' AND duration_minutes IS NULL)",
            name="ck_product_service_duration",
        ),
    )

    kind: Mapped[ProductKind] = mapped_column(
        Enum(
            ProductKind,
            name="product_kind",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda kind_enum: [kind.value for kind in kind_enum],
        ),
        index=True,
        nullable=False,
    )
    owner_email: Mapped[str | None] = mapped_column(String(255), index=True)
    business_id: Mapped[str | None] = mapped_column(
        ForeignKey("businesses.id", ondelete="RESTRICT"), index=True
    )
    currency: Mapped[str] = mapped_column(String(3), default="BRL", nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    image_urls: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    video_urls: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    default_workflow_template: Mapped[list[dict[str, object]]] = mapped_column(
        JSON, nullable=False
    )

    items = relationship("OrderItem", back_populates="product")
    business = relationship("Business", back_populates="products")
    stock = relationship(
        "ProductStock",
        back_populates="product",
        uselist=False,
        cascade="all, delete-orphan",
    )
    ingredients = relationship(
        "ProductIngredient", back_populates="product", cascade="all, delete-orphan"
    )

    @property
    def stock_qty(self) -> int:
        if self.stock is None:
            return 0
        return self.stock.quantity

    @property
    def available_stock_qty(self) -> int:
        if self.stock is None:
            return 0
        return self.stock.quantity - self.stock.reserved_quantity

    @property
    def reserved_stock_qty(self) -> int:
        if self.stock is None:
            return 0
        return self.stock.reserved_quantity

    @property
    def business_name(self) -> str | None:
        return self.business.public_name if self.business is not None else None

    @property
    def min_stock_qty(self) -> int:
        if self.stock is None:
            return 0
        return self.stock.min_quantity

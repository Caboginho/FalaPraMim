from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.supplier import SupplierOut


class RawMaterialSourceProduct(BaseModel):
    id: str
    name: str
    owner_email: str | None = None

    model_config = ConfigDict(from_attributes=True)


class RawMaterialBase(BaseModel):
    name: str
    unit: str
    stock_qty: int = 0
    min_stock_qty: int = 0
    cost_cents: int = 0
    is_active: bool = True
    supplier_id: str | None = None
    source_product_id: str | None = None


class RawMaterialCreate(RawMaterialBase):
    pass


class RawMaterialUpdate(BaseModel):
    name: str | None = None
    unit: str | None = None
    stock_qty: int | None = None
    min_stock_qty: int | None = None
    cost_cents: int | None = None
    is_active: bool | None = None
    supplier_id: str | None = None
    source_product_id: str | None = None


class RawMaterialOut(RawMaterialBase):
    id: str
    owner_email: str
    created_at: datetime
    updated_at: datetime
    supplier: SupplierOut | None = None
    source_product: RawMaterialSourceProduct | None = None

    model_config = ConfigDict(from_attributes=True)

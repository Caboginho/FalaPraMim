from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import PurchaseStatus, SupplierType
from app.schemas.supplier import SupplierOut


class PurchaseItemCreate(BaseModel):
    raw_material_id: str
    quantity: int
    unit_cost_cents: int


class SupplierInline(BaseModel):
    supplier_type: SupplierType
    admin_profile_id: str | None = None
    name: str | None = None
    contact_name: str | None = None
    phone: str | None = None
    email: str | None = None
    tax_id: str | None = None
    address_line: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    pix_key: str | None = None
    bank_name: str | None = None
    bank_agency: str | None = None
    bank_account: str | None = None


class PurchaseCreate(BaseModel):
    supplier_id: str | None = None
    supplier: SupplierInline | None = None
    items: list[PurchaseItemCreate]


class PurchaseItemOut(BaseModel):
    id: str
    raw_material_id: str
    quantity: int
    unit_cost_cents: int

    model_config = ConfigDict(from_attributes=True)


class PurchaseAttachmentOut(BaseModel):
    id: str
    purchase_id: str
    file_name: str
    content_type: str
    file_path: str
    size_bytes: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PurchaseOut(BaseModel):
    id: str
    owner_email: str
    supplier_name: str
    supplier: SupplierOut | None = None
    status: PurchaseStatus
    total_cents: int
    created_at: datetime
    updated_at: datetime
    items: list[PurchaseItemOut]
    attachments: list[PurchaseAttachmentOut] = []

    model_config = ConfigDict(from_attributes=True)


class PurchaseStatusUpdate(BaseModel):
    status: PurchaseStatus

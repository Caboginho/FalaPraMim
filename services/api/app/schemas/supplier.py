from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import SupplierType


class SupplierBase(BaseModel):
    supplier_type: SupplierType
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
    admin_profile_id: str | None = None


class SupplierCreate(SupplierBase):
    pass


class SupplierUpdate(BaseModel):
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


class SupplierOut(SupplierBase):
    id: str
    owner_email: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PlatformVendorOut(BaseModel):
    id: str
    owner_email: str
    business_name: str
    contact_name: str
    phone: str

    model_config = ConfigDict(from_attributes=True)

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AdminProfileBase(BaseModel):
    business_name: str
    contact_name: str
    phone: str
    address_line: str
    city: str
    state: str
    postal_code: str
    cpf_cnpj: str
    pix_key: str
    bank_name: str
    bank_agency: str
    bank_account: str


class AdminProfileIn(AdminProfileBase):
    pass


class AdminProfileOut(AdminProfileBase):
    id: str
    owner_email: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

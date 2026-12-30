from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.business import BusinessRole, MembershipStatus


class BusinessCreate(BaseModel):
    public_name: str = Field(min_length=2, max_length=255)
    legal_name: str | None = Field(default=None, max_length=255)
    tax_country: str = Field(default="BR", min_length=2, max_length=2)
    timezone: str = Field(default="America/Bahia", max_length=64)
    default_currency: str = Field(default="BRL", min_length=3, max_length=3)

    @field_validator("public_name", "legal_name")
    @classmethod
    def strip_names(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("O nome não pode ficar vazio")
        return cleaned

    @field_validator("tax_country")
    @classmethod
    def normalize_country(cls, value: str) -> str:
        value = value.strip().upper()
        if not value.isalpha():
            raise ValueError("Use um código de país ISO de duas letras")
        return value

    @field_validator("default_currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        value = value.strip().upper()
        if len(value) != 3 or not value.isalpha():
            raise ValueError("Use um código de moeda ISO de três letras")
        return value

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        value = value.strip()
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("Fuso horário IANA inválido") from exc
        return value


class BusinessOut(BaseModel):
    id: str
    slug: str
    public_name: str
    legal_name: str | None
    tax_country: str
    timezone: str
    default_currency: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BusinessMembershipOut(BusinessOut):
    membership_id: str
    member_role: BusinessRole
    membership_status: MembershipStatus


class BusinessMemberInvite(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    role: BusinessRole

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class BusinessMemberUpdate(BaseModel):
    role: BusinessRole | None = None
    status: MembershipStatus | None = None


class BusinessMemberOut(BaseModel):
    id: str
    business_id: str
    user_id: str
    email: str
    name: str | None
    role: BusinessRole
    status: MembershipStatus
    accepted_at: datetime | None


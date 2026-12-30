from __future__ import annotations

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class AdminProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "admin_profiles"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), unique=True, nullable=False
    )
    owner_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    business_name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    address_line: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(50), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    cpf_cnpj: Mapped[str] = mapped_column(String(30), nullable=False)
    pix_key: Mapped[str] = mapped_column(String(120), nullable=False)
    bank_name: Mapped[str] = mapped_column(String(120), nullable=False)
    bank_agency: Mapped[str] = mapped_column(String(30), nullable=False)
    bank_account: Mapped[str] = mapped_column(String(40), nullable=False)

    user = relationship("User", back_populates="admin_profile")

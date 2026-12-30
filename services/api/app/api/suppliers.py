from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_seller
from app.db.session import get_db
from app.models.admin_profile import AdminProfile
from app.models.enums import SupplierType
from app.models.product import Product
from app.models.supplier import Supplier
from app.schemas.supplier import (
    PlatformVendorOut,
    SupplierCreate,
    SupplierOut,
    SupplierUpdate,
)

router = APIRouter(prefix="/suppliers", tags=["suppliers"])


@router.get("", response_model=list[SupplierOut])
def list_suppliers(
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> list[Supplier]:
    stmt = select(Supplier).where(Supplier.owner_email == user.email)
    return list(db.execute(stmt).scalars().all())


@router.get("/platform", response_model=list[PlatformVendorOut])
def list_platform_suppliers(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_seller),
) -> list[AdminProfile]:
    stmt = (
        select(AdminProfile)
        .join(Product, Product.owner_email == AdminProfile.owner_email)
        .distinct()
    )
    return list(db.execute(stmt).scalars().all())


@router.post("", response_model=SupplierOut, status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> Supplier:
    if payload.supplier_type == SupplierType.PLATFORM:
        if not payload.admin_profile_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admin profile required for platform supplier",
            )
        profile = db.get(AdminProfile, payload.admin_profile_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Platform supplier not found",
            )
        supplier = _get_or_create_platform_supplier(db, user.email, profile)
        db.commit()
        db.refresh(supplier)
        return supplier

    if not payload.name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supplier name is required",
        )
    supplier = Supplier(
        owner_email=user.email,
        supplier_type=SupplierType.EXTERNAL,
        name=payload.name,
        contact_name=payload.contact_name,
        phone=payload.phone,
        email=payload.email,
        tax_id=payload.tax_id,
        address_line=payload.address_line,
        city=payload.city,
        state=payload.state,
        postal_code=payload.postal_code,
        pix_key=payload.pix_key,
        bank_name=payload.bank_name,
        bank_agency=payload.bank_agency,
        bank_account=payload.bank_account,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


@router.put("/{supplier_id}", response_model=SupplierOut)
def update_supplier(
    supplier_id: str,
    payload: SupplierUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> Supplier:
    supplier = db.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found"
        )
    if supplier.owner_email != user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    if supplier.supplier_type == SupplierType.PLATFORM:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Platform supplier is read-only",
        )
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(supplier, key, value)
    supplier.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(supplier)
    return supplier


@router.delete("/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplier(
    supplier_id: str,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> None:
    supplier = db.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found"
        )
    if supplier.owner_email != user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    db.delete(supplier)
    db.commit()


def _get_or_create_platform_supplier(
    db: Session, owner_email: str, profile: AdminProfile
) -> Supplier:
    supplier = db.execute(
        select(Supplier).where(
            Supplier.owner_email == owner_email,
            Supplier.admin_profile_id == profile.id,
        )
    ).scalar_one_or_none()
    if supplier is not None:
        return supplier
    supplier = Supplier(
        owner_email=owner_email,
        supplier_type=SupplierType.PLATFORM,
        name=profile.business_name,
        contact_name=profile.contact_name,
        phone=profile.phone,
        email=profile.owner_email,
        tax_id=profile.cpf_cnpj,
        address_line=profile.address_line,
        city=profile.city,
        state=profile.state,
        postal_code=profile.postal_code,
        pix_key=profile.pix_key,
        bank_name=profile.bank_name,
        bank_agency=profile.bank_agency,
        bank_account=profile.bank_account,
        admin_profile_id=profile.id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db.add(supplier)
    db.flush()
    return supplier

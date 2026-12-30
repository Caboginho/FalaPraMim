from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import CurrentUser, require_seller
from app.db.session import get_db
from app.models.admin_profile import AdminProfile
from app.models.enums import SupplierType
from app.models.product import Product
from app.models.raw_material import RawMaterial
from app.models.supplier import Supplier
from app.schemas.raw_material import (
    RawMaterialCreate,
    RawMaterialOut,
    RawMaterialUpdate,
)

router = APIRouter(prefix="/raw-materials", tags=["raw-materials"])


@router.get("", response_model=list[RawMaterialOut])
def list_raw_materials(
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> list[RawMaterial]:
    stmt = (
        select(RawMaterial)
        .where(RawMaterial.owner_email == user.email)
        .options(
            selectinload(RawMaterial.supplier),
            selectinload(RawMaterial.source_product),
        )
    )
    return list(db.execute(stmt).scalars().all())


@router.post("", response_model=RawMaterialOut, status_code=status.HTTP_201_CREATED)
def create_raw_material(
    payload: RawMaterialCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> RawMaterial:
    data = payload.model_dump()
    supplier_id = data.pop("supplier_id", None)
    source_product_id = data.pop("source_product_id", None)
    raw_material = RawMaterial(owner_email=user.email, **data)
    _apply_supplier_links(db, raw_material, user.email, supplier_id, source_product_id)
    db.add(raw_material)
    db.commit()
    db.refresh(raw_material)
    return raw_material


@router.put("/{raw_material_id}", response_model=RawMaterialOut)
def update_raw_material(
    raw_material_id: str,
    payload: RawMaterialUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> RawMaterial:
    raw_material = db.get(RawMaterial, raw_material_id)
    if raw_material is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Raw material not found"
        )
    if raw_material.owner_email != user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    update_data = payload.model_dump(exclude_unset=True)
    supplier_provided = "supplier_id" in update_data
    source_provided = "source_product_id" in update_data
    supplier_id = update_data.pop("supplier_id", None)
    source_product_id = update_data.pop("source_product_id", None)
    for key, value in update_data.items():
        setattr(raw_material, key, value)
    if source_provided:
        if not source_product_id:
            raw_material.source_product_id = None
            raw_material.supplier_id = None
        else:
            _apply_supplier_links(
                db, raw_material, user.email, supplier_id, source_product_id
            )
    elif supplier_provided:
        _apply_supplier_links(db, raw_material, user.email, supplier_id, None)
    db.commit()
    db.refresh(raw_material)
    return raw_material


@router.delete("/{raw_material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_raw_material(
    raw_material_id: str,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> None:
    raw_material = db.get(RawMaterial, raw_material_id)
    if raw_material is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Raw material not found"
        )
    if raw_material.owner_email != user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    db.delete(raw_material)
    db.commit()


def _apply_supplier_links(
    db: Session,
    raw_material: RawMaterial,
    owner_email: str,
    supplier_id: str | None,
    source_product_id: str | None,
) -> None:
    if source_product_id:
        product = db.get(Product, source_product_id)
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source product not found",
            )
        admin_profile = db.execute(
            select(AdminProfile).where(AdminProfile.owner_email == product.owner_email)
        ).scalar_one_or_none()
        if admin_profile is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Platform supplier profile not found",
            )
        supplier = _get_or_create_platform_supplier(db, owner_email, admin_profile)
        raw_material.source_product_id = product.id
        raw_material.supplier_id = supplier.id
        return

    if supplier_id is not None:
        if supplier_id == "":
            raw_material.supplier_id = None
            raw_material.source_product_id = None
            return
        supplier = db.get(Supplier, supplier_id)
        if supplier is None or supplier.owner_email != owner_email:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found"
            )
        raw_material.supplier_id = supplier.id
        raw_material.source_product_id = None


def _get_or_create_platform_supplier(
    db: Session, owner_email: str, admin_profile: AdminProfile
) -> Supplier:
    supplier = db.execute(
        select(Supplier).where(
            Supplier.owner_email == owner_email,
            Supplier.admin_profile_id == admin_profile.id,
        )
    ).scalar_one_or_none()
    if supplier is not None:
        return supplier
    supplier = Supplier(
        owner_email=owner_email,
        supplier_type=SupplierType.PLATFORM,
        name=admin_profile.business_name,
        contact_name=admin_profile.contact_name,
        phone=admin_profile.phone,
        email=admin_profile.owner_email,
        tax_id=admin_profile.cpf_cnpj,
        address_line=admin_profile.address_line,
        city=admin_profile.city,
        state=admin_profile.state,
        postal_code=admin_profile.postal_code,
        pix_key=admin_profile.pix_key,
        bank_name=admin_profile.bank_name,
        bank_agency=admin_profile.bank_agency,
        bank_account=admin_profile.bank_account,
        admin_profile_id=admin_profile.id,
    )
    db.add(supplier)
    db.flush()
    return supplier

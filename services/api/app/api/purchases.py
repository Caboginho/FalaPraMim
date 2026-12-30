from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import CurrentUser, require_seller
from app.db.session import get_db
from app.models.admin_profile import AdminProfile
from app.models.enums import PurchaseStatus, SupplierType
from app.models.purchase import Purchase
from app.models.purchase_attachment import PurchaseAttachment
from app.models.purchase_item import PurchaseItem
from app.models.raw_material import RawMaterial
from app.models.supplier import Supplier
from app.schemas.purchase import (
    PurchaseAttachmentOut,
    PurchaseCreate,
    PurchaseOut,
    PurchaseStatusUpdate,
    SupplierInline,
)

router = APIRouter(prefix="/purchases", tags=["purchases"])
UPLOAD_ROOT = Path("data/uploads")


@router.get("", response_model=list[PurchaseOut])
def list_purchases(
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> list[Purchase]:
    stmt = (
        select(Purchase)
        .where(Purchase.owner_email == user.email)
        .options(
            selectinload(Purchase.items),
            selectinload(Purchase.attachments),
            selectinload(Purchase.supplier),
        )
    )
    return list(db.execute(stmt).scalars().unique().all())


@router.post("", response_model=PurchaseOut, status_code=status.HTTP_201_CREATED)
def create_purchase(
    payload: PurchaseCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> Purchase:
    if not payload.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No items provided"
        )
    supplier = _resolve_supplier(db, user.email, payload)
    raw_material_ids = [item.raw_material_id for item in payload.items]
    materials = (
        db.execute(
            select(RawMaterial).where(
                RawMaterial.id.in_(raw_material_ids),
                RawMaterial.owner_email == user.email,
            )
        )
        .scalars()
        .all()
    )
    material_map = {material.id: material for material in materials}
    if len(material_map) != len(set(raw_material_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid raw material id"
        )

    purchase = Purchase(
        owner_email=user.email,
        supplier_id=supplier.id,
        supplier_name=supplier.name,
        status=PurchaseStatus.REQUESTED,
        total_cents=0,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db.add(purchase)
    db.flush()

    total_cents = 0
    for item in payload.items:
        total_cents += item.quantity * item.unit_cost_cents
        db.add(
            PurchaseItem(
                purchase_id=purchase.id,
                raw_material_id=item.raw_material_id,
                quantity=item.quantity,
                unit_cost_cents=item.unit_cost_cents,
            )
        )
    purchase.total_cents = total_cents
    db.commit()
    db.refresh(purchase)
    return purchase


@router.post(
    "/{purchase_id}/attachments",
    response_model=PurchaseAttachmentOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_purchase_attachment(
    purchase_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> PurchaseAttachment:
    purchase = db.get(Purchase, purchase_id)
    if purchase is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Purchase not found"
        )
    if purchase.owner_email != user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    if not file.content_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid attachment type",
        )
    allowed = (
        file.content_type.startswith("image/") or file.content_type == "application/pdf"
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF or image files are allowed",
        )

    purchase_dir = UPLOAD_ROOT / "purchases" / purchase.id
    purchase_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "attachment").name
    stored_name = f"{uuid4().hex}_{safe_name}"
    dest_path = purchase_dir / stored_name
    content = await file.read()
    dest_path.write_bytes(content)

    attachment = PurchaseAttachment(
        purchase_id=purchase.id,
        file_name=safe_name,
        content_type=file.content_type,
        file_path=str(Path("uploads") / "purchases" / purchase.id / stored_name),
        size_bytes=len(content),
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


@router.get("/{purchase_id}/attachments", response_model=list[PurchaseAttachmentOut])
def list_purchase_attachments(
    purchase_id: str,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> list[PurchaseAttachment]:
    purchase = db.get(Purchase, purchase_id)
    if purchase is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Purchase not found"
        )
    if purchase.owner_email != user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    stmt = select(PurchaseAttachment).where(
        PurchaseAttachment.purchase_id == purchase_id
    )
    return list(db.execute(stmt).scalars().all())


@router.get("/{purchase_id}/attachments/{attachment_id}")
def download_purchase_attachment(
    purchase_id: str,
    attachment_id: str,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> FileResponse:
    attachment = db.get(PurchaseAttachment, attachment_id)
    if attachment is None or attachment.purchase_id != purchase_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found"
        )
    purchase = db.get(Purchase, purchase_id)
    if purchase is None or purchase.owner_email != user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    file_path = Path(attachment.file_path)
    absolute = UPLOAD_ROOT.parent / file_path
    if not absolute.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="File not found"
        )
    return FileResponse(
        absolute,
        media_type=attachment.content_type,
        filename=attachment.file_name,
    )


@router.patch("/{purchase_id}/status", response_model=PurchaseOut)
def update_purchase_status(
    purchase_id: str,
    payload: PurchaseStatusUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> Purchase:
    purchase = db.get(Purchase, purchase_id)
    if purchase is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Purchase not found"
        )
    if purchase.owner_email != user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    if purchase.status != payload.status:
        purchase.status = payload.status
        purchase.updated_at = datetime.now(UTC)
        if payload.status == PurchaseStatus.RECEIVED:
            _apply_purchase_stock(purchase, db)
    db.commit()
    db.refresh(purchase)
    return purchase


def _apply_purchase_stock(purchase: Purchase, db: Session) -> None:
    for item in purchase.items:
        material = db.get(RawMaterial, item.raw_material_id)
        if material is None:
            continue
        material.stock_qty += item.quantity


def _resolve_supplier(
    db: Session, owner_email: str, payload: PurchaseCreate
) -> Supplier:
    if payload.supplier_id:
        supplier = db.get(Supplier, payload.supplier_id)
        if supplier is None or supplier.owner_email != owner_email:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found"
            )
        return supplier

    if payload.supplier is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supplier is required",
        )
    return _resolve_inline_supplier(db, owner_email, payload.supplier)


def _resolve_inline_supplier(
    db: Session, owner_email: str, supplier: SupplierInline
) -> Supplier:
    if supplier.supplier_type == SupplierType.PLATFORM:
        if not supplier.admin_profile_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admin profile required for platform supplier",
            )
        profile = db.get(AdminProfile, supplier.admin_profile_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Platform supplier not found",
            )
        return _get_or_create_platform_supplier(db, owner_email, profile)

    if not supplier.name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supplier name is required",
        )
    new_supplier = Supplier(
        owner_email=owner_email,
        supplier_type=SupplierType.EXTERNAL,
        name=supplier.name,
        contact_name=supplier.contact_name,
        phone=supplier.phone,
        email=supplier.email,
        tax_id=supplier.tax_id,
        address_line=supplier.address_line,
        city=supplier.city,
        state=supplier.state,
        postal_code=supplier.postal_code,
        pix_key=supplier.pix_key,
        bank_name=supplier.bank_name,
        bank_agency=supplier.bank_agency,
        bank_account=supplier.bank_account,
    )
    db.add(new_supplier)
    db.flush()
    return new_supplier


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
    )
    db.add(supplier)
    db.flush()
    return supplier

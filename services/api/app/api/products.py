from __future__ import annotations

import unicodedata

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.business_access import MANAGEMENT_ROLES, resolve_business_membership
from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_db
from app.models.business import Business, BusinessMember, MembershipStatus
from app.models.enums import ProductKind
from app.models.product import Product
from app.models.product_ingredient import ProductIngredient
from app.models.product_stock import ProductStock
from app.models.raw_material import RawMaterial
from app.schemas.product import ProductCreate, ProductOut, ProductUpdate
from app.services.inventory import record_opening_stock, set_product_stock

router = APIRouter(prefix="/products", tags=["products"])

_ACCENT_GROUPS = {
    "a": "áàâãä",
    "e": "éèêë",
    "i": "íìîï",
    "o": "óòôõö",
    "u": "úùûü",
    "c": "ç",
    "n": "ñ",
}


def _normalize_search_text(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _accent_insensitive_column(column):
    expression = column
    for plain, accented_chars in _ACCENT_GROUPS.items():
        for accented in accented_chars:
            expression = func.replace(expression, accented, plain)
            expression = func.replace(expression, accented.upper(), plain)
    return func.lower(expression)


@router.get("", response_model=list[ProductOut])
def list_products(
    kind: ProductKind | None = Query(default=None),
    is_active: bool | None = Query(default=True),
    business_id: str | None = Query(default=None),
    q: str | None = Query(default=None, alias="q"),
    db: Session = Depends(get_db),
) -> list[Product]:
    stmt = (
        select(Product)
        .outerjoin(Business, Business.id == Product.business_id)
        .where(or_(Product.business_id.is_(None), Business.status == "active"))
        .options(selectinload(Product.ingredients), selectinload(Product.business))
    )
    if kind is not None:
        stmt = stmt.where(Product.kind == kind)
    if is_active is not None:
        stmt = stmt.where(Product.is_active == is_active)
    if business_id is not None:
        stmt = stmt.where(Product.business_id == business_id)
    if q:
        pattern = f"%{_normalize_search_text(q.strip())}%"
        stmt = stmt.where(
            or_(
                _accent_insensitive_column(Product.name).like(pattern),
                _accent_insensitive_column(Product.category).like(pattern),
                _accent_insensitive_column(Product.description).like(pattern),
                _accent_insensitive_column(Business.public_name).like(pattern),
            )
        )
    return list(db.execute(stmt).scalars().all())


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    business_id: str | None = Header(default=None, alias="X-Business-Id"),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> Product:
    business, _ = resolve_business_membership(
        db, user, business_id, allowed_roles=MANAGEMENT_ROLES
    )
    product = Product(
        kind=payload.kind,
        owner_email=user.email,
        business_id=business.id,
        currency=business.default_currency,
        name=payload.name,
        category=payload.category,
        description=payload.description,
        price_cents=payload.price_cents,
        duration_minutes=payload.duration_minutes,
        is_active=payload.is_active,
        featured=payload.featured,
        image_urls=payload.image_urls,
        video_urls=payload.video_urls,
        default_workflow_template=[
            item.model_dump() for item in payload.default_workflow_template
        ],
    )
    db.add(product)
    db.flush()
    _set_ingredients(product, payload.ingredients, db, user.email)
    stock = ProductStock(
        product_id=product.id,
        owner_email=user.email,
        quantity=payload.stock_qty,
        min_quantity=payload.min_stock_qty,
    )
    db.add(stock)
    record_opening_stock(
        db, product=product, quantity=payload.stock_qty, actor_user_id=user.id
    )
    db.commit()
    db.refresh(product)
    return product


@router.put("/{product_id}", response_model=ProductOut)
def update_product(
    product_id: str,
    payload: ProductUpdate,
    business_id: str | None = Header(default=None, alias="X-Business-Id"),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )
    _require_product_manager(db, user, product, business_id)

    update_data = payload.model_dump(exclude_unset=True)
    ingredients = update_data.pop("ingredients", None)
    target_kind = update_data.get("kind", product.kind)
    target_duration = update_data.get("duration_minutes", product.duration_minutes)
    if target_kind == ProductKind.SERVICE:
        if target_duration is None:
            target_duration = 60
        if not 15 <= target_duration <= 480 or target_duration % 15:
            raise HTTPException(
                status_code=422,
                detail="Duração do serviço: múltipla de 15 min, de 15 a 480.",
            )
        update_data["duration_minutes"] = target_duration
    elif target_duration is not None:
        if (
            "duration_minutes" in update_data
            and update_data["duration_minutes"] is not None
        ):
            raise HTTPException(
                status_code=422,
                detail="Produtos físicos não usam duração de atendimento",
            )
        update_data["duration_minutes"] = None
    if (
        "default_workflow_template" in update_data
        and update_data["default_workflow_template"] is not None
    ):
        template_items = update_data["default_workflow_template"]
        update_data["default_workflow_template"] = [
            item.model_dump() if hasattr(item, "model_dump") else item
            for item in template_items
        ]
    for key, value in update_data.items():
        if key in {"stock_qty", "min_stock_qty"}:
            continue
        setattr(product, key, value)
    _update_product_stock(product, user.email, update_data, db, user.id)
    if ingredients is not None:
        _set_ingredients(product, ingredients, db, user.email)
    db.commit()
    db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: str,
    business_id: str | None = Header(default=None, alias="X-Business-Id"),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> None:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )
    _require_product_manager(db, user, product, business_id)
    db.delete(product)
    db.commit()


@router.get("/mine", response_model=list[ProductOut])
def list_my_products(
    business_id: str | None = Header(default=None, alias="X-Business-Id"),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[Product]:
    if business_id:
        business, _ = resolve_business_membership(
            db, user, business_id, allowed_roles=MANAGEMENT_ROLES
        )
        stmt = select(Product).where(Product.business_id == business.id)
    else:
        business_ids = (
            db.execute(
                select(BusinessMember.business_id).where(
                    BusinessMember.user_id == user.id,
                    BusinessMember.status == MembershipStatus.ACTIVE,
                    BusinessMember.role.in_(MANAGEMENT_ROLES),
                )
            )
            .scalars()
            .all()
        )
        if len(business_ids) > 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Informe X-Business-Id quando houver mais de um negócio ativo",
            )
        stmt = select(Product).where(
            or_(
                Product.business_id.in_(business_ids),
                Product.owner_email == user.email,
            )
        )
    stmt = stmt.options(selectinload(Product.ingredients))
    return list(db.execute(stmt).scalars().all())


def _require_product_manager(
    db: Session,
    user: CurrentUser,
    product: Product,
    business_id: str | None,
) -> None:
    target_business_id = business_id or product.business_id
    if target_business_id is not None:
        business, _ = resolve_business_membership(
            db, user, target_business_id, allowed_roles=MANAGEMENT_ROLES
        )
        if product.business_id != business.id:
            raise HTTPException(status_code=404, detail="Produto não encontrado")
        return
    if product.owner_email != user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")


def _update_product_stock(
    product: Product,
    owner_email: str,
    data: dict[str, object],
    db: Session,
    actor_user_id: str,
) -> None:
    if "stock_qty" not in data and "min_stock_qty" not in data:
        return
    stock = product.stock
    if stock is None:
        initial_quantity = int(data.get("stock_qty") or 0)
        stock = ProductStock(
            product_id=product.id,
            owner_email=owner_email,
            quantity=initial_quantity,
            reserved_quantity=0,
            min_quantity=0,
        )
        db.add(stock)
        db.flush()
        record_opening_stock(
            db,
            product=product,
            quantity=initial_quantity,
            actor_user_id=actor_user_id,
        )
    elif "stock_qty" in data and data["stock_qty"] is not None:
        set_product_stock(
            db,
            product=product,
            stock=stock,
            new_quantity=int(data["stock_qty"]),
            actor_user_id=actor_user_id,
        )
    if "min_stock_qty" in data and data["min_stock_qty"] is not None:
        stock.min_quantity = int(data["min_stock_qty"])


def _set_ingredients(
    product: Product,
    ingredients: list[object],
    db: Session,
    owner_email: str,
) -> None:
    ingredient_items: list[ProductIngredient] = []
    raw_material_ids: list[str] = []
    for item in ingredients:
        if hasattr(item, "raw_material_id"):
            raw_material_id = item.raw_material_id
            quantity = item.quantity
            unit = item.unit
        else:
            raw_material_id = item.get("raw_material_id")
            quantity = item.get("quantity")
            unit = item.get("unit")
        if not raw_material_id or quantity is None or unit is None:
            continue
        raw_material_ids.append(str(raw_material_id))
        ingredient_items.append(
            ProductIngredient(
                raw_material_id=str(raw_material_id),
                quantity=int(quantity),
                unit=str(unit),
            )
        )

    if not raw_material_ids:
        product.ingredients = []
        return

    materials = (
        db.execute(
            select(RawMaterial).where(
                RawMaterial.id.in_(raw_material_ids),
                RawMaterial.owner_email == owner_email,
            )
        )
        .scalars()
        .all()
    )
    material_map = {material.id: material for material in materials}
    if len(material_map) != len(set(raw_material_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid raw material id",
        )
    product.ingredients = ingredient_items

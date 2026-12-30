from __future__ import annotations

import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.businesses import ensure_legacy_business
from app.models.admin_profile import AdminProfile
from app.models.business import Business
from app.models.enums import (
    OrderStatus,
    ProductKind,
    PurchaseStatus,
    SupplierType,
    TaskStatus,
    UserRole,
)
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.product_ingredient import ProductIngredient
from app.models.product_stock import ProductStock
from app.models.purchase import Purchase
from app.models.purchase_item import PurchaseItem
from app.models.raw_material import RawMaterial
from app.models.schedule import Schedule
from app.models.supplier import Supplier
from app.models.task import Task
from app.models.user import User

SEED_DIR = Path(__file__).resolve().parents[1] / "seed"

ADMIN_PROFILE_DATA = {
    "admin@cocadaboa.local": {
        "business_name": "Doceria CocadaBoa",
        "contact_name": "Equipe CocadaBoa",
        "phone": "(11) 99999-0000",
        "address_line": "Rua das Docas, 123",
        "city": "Sao Paulo",
        "state": "SP",
        "postal_code": "01000-000",
        "cpf_cnpj": "00.000.000/0001-00",
        "pix_key": "admin@cocadaboa.local",
        "bank_name": "Banco do Brasil",
        "bank_agency": "0001",
        "bank_account": "12345-6",
    },
    "admin2@cocadaboa.local": {
        "business_name": "Doces do Sul",
        "contact_name": "Atendimento Sul",
        "phone": "(51) 98888-0000",
        "address_line": "Av. das Flores, 980",
        "city": "Porto Alegre",
        "state": "RS",
        "postal_code": "90000-000",
        "cpf_cnpj": "11.111.111/0001-11",
        "pix_key": "admin2@cocadaboa.local",
        "bank_name": "Caixa",
        "bank_agency": "0101",
        "bank_account": "99887-1",
    },
    "admin3@cocadaboa.local": {
        "business_name": "Cacau Real",
        "contact_name": "Time Cacau",
        "phone": "(31) 97777-0000",
        "address_line": "Rua do Cacau, 45",
        "city": "Belo Horizonte",
        "state": "MG",
        "postal_code": "30000-000",
        "cpf_cnpj": "22.222.222/0001-22",
        "pix_key": "admin3@cocadaboa.local",
        "bank_name": "Itau",
        "bank_agency": "3201",
        "bank_account": "66778-9",
    },
    "insumos@plataforma.local": {
        "business_name": "CocoFino Insumos",
        "contact_name": "Carla Insumos",
        "phone": "(41) 96666-0000",
        "address_line": "Rua do Coco, 77",
        "city": "Curitiba",
        "state": "PR",
        "postal_code": "80000-000",
        "cpf_cnpj": "33.333.333/0001-33",
        "pix_key": "insumos@plataforma.local",
        "bank_name": "Bradesco",
        "bank_agency": "2210",
        "bank_account": "44556-7",
    },
    "embalagens@plataforma.local": {
        "business_name": "Embalagens Sul",
        "contact_name": "Paula Embalagens",
        "phone": "(48) 95555-0000",
        "address_line": "Rua da Caixa, 120",
        "city": "Florianopolis",
        "state": "SC",
        "postal_code": "88000-000",
        "cpf_cnpj": "44.444.444/0001-44",
        "pix_key": "embalagens@plataforma.local",
        "bank_name": "Santander",
        "bank_agency": "0102",
        "bank_account": "33445-6",
    },
    "logistica@plataforma.local": {
        "business_name": "Entrega Rapida",
        "contact_name": "Equipe Logistica",
        "phone": "(21) 94444-0000",
        "address_line": "Av. do Transporte, 500",
        "city": "Rio de Janeiro",
        "state": "RJ",
        "postal_code": "20000-000",
        "cpf_cnpj": "55.555.555/0001-55",
        "pix_key": "logistica@plataforma.local",
        "bank_name": "Nubank",
        "bank_agency": "0001",
        "bank_account": "55221-8",
    },
}


def seed_all(db: Session) -> None:
    _seed_admin(db)
    _seed_users(db)
    _seed_products(db)
    _seed_suppliers(db)
    _seed_raw_materials(db)
    _seed_product_ingredients(db)
    _seed_purchases(db)
    _seed_orders(db)
    _seed_year_activity(db)


def _seed_admin(db: Session) -> None:
    admin_email = "admin@cocadaboa.local"
    existing_admin = db.execute(
        select(User).where(User.email == admin_email)
    ).scalar_one_or_none()
    if existing_admin is None:
        admin = User(
            google_sub="seed-admin",
            email=admin_email,
            name="Admin",
            role=UserRole.ADMIN,
            region="southeast",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db.add(admin)
        db.commit()
        _seed_admin_profile(db, admin, ADMIN_PROFILE_DATA.get(admin_email))
    else:
        if existing_admin.role != UserRole.ADMIN:
            existing_admin.role = UserRole.ADMIN
            db.commit()
        _seed_admin_profile(db, existing_admin, ADMIN_PROFILE_DATA.get(admin_email))


def _seed_products(db: Session) -> None:
    seed_file = SEED_DIR / "products.json"
    if not seed_file.exists():
        raise FileNotFoundError(f"Seed file not found: {seed_file}")

    raw = json.loads(seed_file.read_text(encoding="utf-8"))
    for entry in raw:
        name = entry.get("name")
        if not name:
            continue
        existing = db.execute(
            select(Product).where(Product.name == name)
        ).scalar_one_or_none()
        if existing is not None:
            continue
        product = Product(
            kind=ProductKind(entry["kind"]),
            owner_email=entry.get("owner_email"),
            business_id=_legacy_business_id(db, entry.get("owner_email")),
            currency="BRL",
            name=name,
            category=entry.get("category"),
            description=entry.get("description"),
            price_cents=entry["price_cents"],
            is_active=entry.get("is_active", True),
            featured=entry.get("featured", False),
            image_urls=entry.get("image_urls", []),
            video_urls=entry.get("video_urls", []),
            default_workflow_template=entry.get("default_workflow_template", []),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db.add(product)
        db.flush()
        stock = ProductStock(
            product_id=product.id,
            owner_email=product.owner_email or "",
            quantity=entry.get("stock_qty", 0),
            min_quantity=entry.get("min_stock_qty", 0),
        )
        db.add(stock)
    db.commit()


def _seed_suppliers(db: Session) -> None:
    owner_email = "admin@cocadaboa.local"
    platform_vendors = [
        "insumos@plataforma.local",
        "embalagens@plataforma.local",
        "logistica@plataforma.local",
        "admin2@cocadaboa.local",
        "admin3@cocadaboa.local",
    ]
    for email in platform_vendors:
        profile = db.execute(
            select(AdminProfile).where(AdminProfile.owner_email == email)
        ).scalar_one_or_none()
        if profile is None:
            continue
        _get_or_create_platform_supplier(db, owner_email, profile)
    existing_external = db.execute(
        select(Supplier).where(
            Supplier.owner_email == owner_email,
            Supplier.supplier_type == SupplierType.EXTERNAL,
        )
    ).scalar_one_or_none()
    if existing_external is None:
        db.add(
            Supplier(
                owner_email=owner_email,
                supplier_type=SupplierType.EXTERNAL,
                name="Fornecedor Local",
                contact_name="Joao Fornecedor",
                phone="(11) 90000-1111",
                email="fornecedor@local.test",
                tax_id="66.666.666/0001-66",
                address_line="Rua do Mercado, 10",
                city="Sao Paulo",
                state="SP",
                postal_code="01100-000",
                pix_key="fornecedor@local.test",
                bank_name="Itau",
                bank_agency="3301",
                bank_account="77889-0",
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
        )
    db.commit()


def _seed_users(db: Session) -> None:
    users = [
        ("cliente1@cocadaboa.local", UserRole.USER, "south"),
        ("cliente2@cocadaboa.local", UserRole.USER, "northeast"),
        ("cliente3@cocadaboa.local", UserRole.USER, "north"),
        ("cliente4@cocadaboa.local", UserRole.USER, "southeast"),
        ("cliente5@cocadaboa.local", UserRole.USER, "midwest"),
        ("admin2@cocadaboa.local", UserRole.ADMIN, "southeast"),
        ("admin3@cocadaboa.local", UserRole.ADMIN, "south"),
        ("insumos@plataforma.local", UserRole.ADMIN, "south"),
        ("embalagens@plataforma.local", UserRole.ADMIN, "south"),
        ("logistica@plataforma.local", UserRole.ADMIN, "southeast"),
    ]
    for email, role, region in users:
        existing = db.execute(
            select(User).where(User.email == email)
        ).scalar_one_or_none()
        if existing is None:
            user = User(
                google_sub=f"seed:{email}",
                email=email,
                name=email.split("@")[0],
                role=role,
                region=region,
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
            db.add(user)
            db.flush()
            if role == UserRole.ADMIN:
                _seed_admin_profile(db, user, ADMIN_PROFILE_DATA.get(email))
        else:
            if role == UserRole.ADMIN:
                _seed_admin_profile(db, existing, ADMIN_PROFILE_DATA.get(email))
    db.commit()


def _seed_orders(db: Session) -> None:
    products = db.execute(select(Product)).scalars().all()
    product_map = {product.name: product for product in products}
    orders_to_seed = [
        (
            "cliente1@cocadaboa.local",
            [("Kit CocadaBoa - 4 unidades", 1)],
        ),
        ("cliente2@cocadaboa.local", [("Kit CocadaBoa - 8 unidades", 1)]),
        ("cliente3@cocadaboa.local", [("Kit CocadaBoa - 12 unidades", 1)]),
    ]
    for email, item_specs in orders_to_seed:
        user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if user is None:
            continue
        if db.execute(select(Order).where(Order.user_id == user.id)).first():
            continue
        items: list[tuple[Product, int]] = []
        for name, qty in item_specs:
            product = product_map.get(name)
            if product is None:
                continue
            items.append((product, qty))
        if not items:
            continue
        _create_order_with_tasks(db, user.id, items)


def _seed_year_activity(db: Session) -> None:
    now = datetime.now(UTC)
    existing = db.execute(
        select(Order.id).where(Order.created_at <= now - timedelta(days=30))
    ).first()
    if existing:
        return
    _seed_year_orders(db, now)
    _seed_year_purchases(db, now)


def _seed_year_orders(db: Session, now: datetime) -> None:
    products = db.execute(select(Product)).scalars().all()
    users = db.execute(select(User).where(User.role == UserRole.USER)).scalars().all()
    if not products or not users:
        return
    rng = random.Random(42)
    weeks = 52
    for week in range(weeks):
        created_at = now - timedelta(days=week * 7)
        buyer = rng.choice(users)
        product_groups: dict[str | None, list[Product]] = {}
        for product in products:
            product_groups.setdefault(product.business_id, []).append(product)
        group = rng.choice(list(product_groups.values()))
        item_count = rng.randint(1, min(3, len(group)))
        chosen = rng.sample(group, k=item_count)
        items = [(product, rng.randint(1, 3)) for product in chosen]
        delivery_method = rng.choice(["pickup", "shipping"])
        if delivery_method == "shipping":
            payment_plan = "pix_full"
            shipping_address = f"Rua das Flores, {100 + week} - Centro"
        else:
            payment_plan = rng.choice(["pix_full", "pix_split"])
            shipping_address = None
        status = _pick_order_status(rng, created_at, now)
        _create_order_with_tasks(
            db,
            buyer.id,
            items,
            created_at=created_at,
            delivery_method=delivery_method,
            payment_plan=payment_plan,
            shipping_address=shipping_address,
            status=status,
        )


def _seed_year_purchases(db: Session, now: datetime) -> None:
    owner_email = "admin@cocadaboa.local"
    materials = (
        db.execute(select(RawMaterial).where(RawMaterial.owner_email == owner_email))
        .scalars()
        .all()
    )
    if not materials:
        return
    suppliers = (
        db.execute(select(Supplier).where(Supplier.owner_email == owner_email))
        .scalars()
        .all()
    )
    if not suppliers:
        return
    rng = random.Random(24)
    for month in range(12):
        created_at = now - timedelta(days=30 * month + 3)
        supplier = rng.choice(suppliers)
        purchase = Purchase(
            owner_email=owner_email,
            supplier_id=supplier.id,
            supplier_name=supplier.name,
            status=PurchaseStatus.RECEIVED,
            total_cents=0,
            created_at=created_at,
            updated_at=created_at,
        )
        db.add(purchase)
        db.flush()
        total_cents = 0
        for material in rng.sample(materials, k=min(2, len(materials))):
            qty = rng.randint(2, 8)
            total_cents += qty * material.cost_cents
            db.add(
                PurchaseItem(
                    purchase_id=purchase.id,
                    raw_material_id=material.id,
                    quantity=qty,
                    unit_cost_cents=material.cost_cents,
                )
            )
            material.stock_qty += qty
        purchase.total_cents = total_cents
    db.commit()


def _compute_due_at(now: datetime, spec: dict[str, object]) -> datetime | None:
    offset_value = spec.get("due_offset_value")
    offset_unit = spec.get("due_offset_unit")
    if offset_value is None:
        offset_value = spec.get("due_days_offset")
        offset_unit = "days" if offset_value is not None else None
    try:
        value = int(offset_value) if offset_value is not None else None
    except (TypeError, ValueError):
        value = None
    if value is None or offset_unit is None:
        return None
    unit = str(offset_unit).lower()
    if unit == "minutes":
        return now + timedelta(minutes=value)
    if unit == "hours":
        return now + timedelta(hours=value)
    if unit == "days":
        return now + timedelta(days=value)
    if unit == "months":
        return now + timedelta(days=value * 30)
    return None


def _create_order_with_tasks(
    db: Session,
    user_id: str,
    items: list[tuple[Product, int]],
    *,
    created_at: datetime | None = None,
    delivery_method: str = "pickup",
    payment_plan: str = "pix_full",
    shipping_address: str | None = None,
    status: OrderStatus | None = None,
) -> None:
    created_at = created_at or datetime.now(UTC)
    status = status or OrderStatus.CREATED
    order = Order(
        user_id=user_id,
        business_id=items[0][0].business_id if items else None,
        status=status,
        total_cents=0,
        currency=items[0][0].currency if items else "BRL",
        delivery_method=delivery_method,
        payment_plan=payment_plan,
        shipping_address=shipping_address,
        created_at=created_at,
        updated_at=created_at,
    )
    db.add(order)
    db.flush()

    total_cents = 0
    for product, qty in items:
        total_cents += product.price_cents * qty
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=qty,
                unit_price_cents=product.price_cents,
                name_snapshot=product.name,
                currency=product.currency,
            )
        )
    order.total_cents = total_cents
    schedule = Schedule(
        order_id=order.id,
        created_at=created_at,
        updated_at=created_at,
    )
    db.add(schedule)
    db.flush()

    task_specs = []
    original_index = 0
    for product, _ in items:
        for template in product.default_workflow_template:
            title = template.get("title")
            if not title:
                continue
            stage = template.get("stage", 20)
            task_specs.append(
                {
                    "title": str(title),
                    "description": template.get("description"),
                    "stage": int(stage) if isinstance(stage, int) else 20,
                    "due_offset_value": template.get("due_offset_value"),
                    "due_offset_unit": template.get("due_offset_unit"),
                    "due_days_offset": template.get("due_days_offset"),
                    "original_index": original_index,
                }
            )
            original_index += 1
    task_specs.sort(key=lambda item: (item["stage"], item["original_index"]))

    now = created_at
    position = 1
    previous_task_id: str | None = None
    tasks: list[Task] = []
    for spec in task_specs:
        due_at = _compute_due_at(now, spec)
        task = Task(
            schedule_id=schedule.id,
            title=spec["title"],
            description=spec["description"],
            status=TaskStatus.PENDING,
            due_at=due_at,
            position=position,
            depends_on_task_id=previous_task_id,
            created_at=now,
            updated_at=now,
        )
        db.add(task)
        db.flush()
        previous_task_id = task.id
        tasks.append(task)
        position += 1
    _apply_task_statuses(tasks, status, created_at)
    order.updated_at = created_at + timedelta(hours=2)
    schedule.updated_at = order.updated_at
    db.commit()


def _pick_order_status(
    rng: random.Random, created_at: datetime, now: datetime
) -> OrderStatus:
    age_days = max((now - created_at).days, 0)
    if rng.random() < 0.04:
        return OrderStatus.CANCELED
    if age_days > 180:
        return rng.choice([OrderStatus.COMPLETED, OrderStatus.DISPATCHED])
    if age_days > 60:
        return rng.choice([OrderStatus.READY, OrderStatus.DISPATCHED])
    if age_days > 14:
        return rng.choice([OrderStatus.IN_PROGRESS, OrderStatus.READY])
    if age_days > 3:
        return rng.choice([OrderStatus.PAID, OrderStatus.IN_PROGRESS])
    return rng.choice([OrderStatus.CREATED, OrderStatus.PAID])


def _apply_task_statuses(
    tasks: list[Task], status: OrderStatus, created_at: datetime
) -> None:
    if not tasks:
        return
    if status == OrderStatus.CANCELED:
        for task in tasks:
            task.status = TaskStatus.CANCELED
            task.updated_at = created_at + timedelta(hours=1)
        return
    if status in {OrderStatus.CREATED, OrderStatus.PAID}:
        return
    if status == OrderStatus.COMPLETED:
        for task in tasks:
            task.status = TaskStatus.DONE
            task.updated_at = created_at + timedelta(days=1)
        return
    if status == OrderStatus.IN_PROGRESS:
        tasks[0].status = TaskStatus.DONE
        tasks[0].updated_at = created_at + timedelta(hours=4)
        if len(tasks) > 1:
            tasks[1].status = TaskStatus.DOING
            tasks[1].updated_at = created_at + timedelta(hours=6)
        return
    if status == OrderStatus.READY:
        for task in tasks[:-1]:
            task.status = TaskStatus.DONE
            task.updated_at = created_at + timedelta(hours=8)
        tasks[-1].status = TaskStatus.PENDING
        return
    if status == OrderStatus.DISPATCHED:
        for task in tasks[:-1]:
            task.status = TaskStatus.DONE
            task.updated_at = created_at + timedelta(hours=10)
        tasks[-1].status = TaskStatus.DOING
        tasks[-1].updated_at = created_at + timedelta(hours=12)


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


def _seed_admin_profile(
    db: Session, user: User, overrides: dict[str, str] | None = None
) -> None:
    existing = db.execute(
        select(AdminProfile).where(AdminProfile.user_id == user.id)
    ).scalar_one_or_none()
    if existing is not None:
        ensure_legacy_business(db, user, existing)
        return
    profile_data = {
        "business_name": "CocadaBoa",
        "contact_name": user.name or "Admin",
        "phone": "(11) 99999-0000",
        "address_line": "Rua das Docas, 123",
        "city": "Sao Paulo",
        "state": "SP",
        "postal_code": "01000-000",
        "cpf_cnpj": "00.000.000/0001-00",
        "pix_key": user.email,
        "bank_name": "Banco do Brasil",
        "bank_agency": "0001",
        "bank_account": "12345-6",
    }
    if overrides:
        profile_data.update(overrides)
    profile = AdminProfile(
        user_id=user.id,
        owner_email=user.email,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        **profile_data,
    )
    db.add(profile)
    db.flush()
    ensure_legacy_business(db, user, profile)


def _legacy_business_id(db: Session, owner_email: str | None) -> str | None:
    if not owner_email:
        return None
    profile = db.execute(
        select(AdminProfile).where(AdminProfile.owner_email == owner_email)
    ).scalar_one_or_none()
    if profile is None:
        return None
    business = db.execute(
        select(Business).where(Business.legacy_admin_profile_id == profile.id)
    ).scalar_one_or_none()
    return business.id if business else None


def _seed_raw_materials(db: Session) -> None:
    owner_email = "admin@cocadaboa.local"
    products = db.execute(select(Product)).scalars().all()
    product_map = {product.name: product for product in products}
    external_supplier = db.execute(
        select(Supplier).where(
            Supplier.owner_email == owner_email,
            Supplier.supplier_type == SupplierType.EXTERNAL,
        )
    ).scalar_one_or_none()
    materials = [
        {
            "name": "Leite condensado",
            "unit": "lata",
            "stock_qty": 40,
            "min_stock_qty": 10,
            "cost_cents": 490,
            "source_product": "Leite condensado integral",
        },
        {
            "name": "Coco ralado",
            "unit": "kg",
            "stock_qty": 12,
            "min_stock_qty": 4,
            "cost_cents": 3200,
            "source_product": "Coco ralado premium",
        },
        {
            "name": "Chocolate 70% cacau",
            "unit": "kg",
            "stock_qty": 8,
            "min_stock_qty": 3,
            "cost_cents": 6200,
            "source_product": "Chocolate 70% cacau",
        },
        {
            "name": "Caixa kraft",
            "unit": "unid",
            "stock_qty": 60,
            "min_stock_qty": 20,
            "cost_cents": 350,
            "source_product": "Caixa kraft 12 unidades",
        },
        {
            "name": "Etiqueta personalizada",
            "unit": "unid",
            "stock_qty": 120,
            "min_stock_qty": 40,
            "cost_cents": 90,
            "source_product": "Etiqueta personalizada",
        },
        {
            "name": "Papel manteiga",
            "unit": "unid",
            "stock_qty": 200,
            "min_stock_qty": 60,
            "cost_cents": 40,
            "source_product": "Papel manteiga",
        },
        {
            "name": "Acucar cristal",
            "unit": "kg",
            "stock_qty": 25,
            "min_stock_qty": 8,
            "cost_cents": 320,
            "supplier": external_supplier,
        },
    ]
    for entry in materials:
        name = entry["name"]
        existing = db.execute(
            select(RawMaterial).where(RawMaterial.name == name)
        ).scalar_one_or_none()
        if existing is not None:
            continue
        raw_material = RawMaterial(
            owner_email=owner_email,
            name=name,
            unit=entry["unit"],
            stock_qty=entry["stock_qty"],
            min_stock_qty=entry["min_stock_qty"],
            cost_cents=entry["cost_cents"],
            is_active=True,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        source_product_name = entry.get("source_product")
        if source_product_name:
            product = product_map.get(source_product_name)
            if product is not None:
                profile = db.execute(
                    select(AdminProfile).where(
                        AdminProfile.owner_email == product.owner_email
                    )
                ).scalar_one_or_none()
                if profile is not None:
                    supplier = _get_or_create_platform_supplier(
                        db, owner_email, profile
                    )
                    raw_material.source_product_id = product.id
                    raw_material.supplier_id = supplier.id
        supplier = entry.get("supplier")
        if supplier is not None and raw_material.supplier_id is None:
            raw_material.supplier_id = supplier.id
        db.add(raw_material)
    db.commit()


def _seed_product_ingredients(db: Session) -> None:
    owner_email = "admin@cocadaboa.local"
    products = (
        db.execute(select(Product).where(Product.owner_email == owner_email))
        .scalars()
        .all()
    )
    materials = (
        db.execute(select(RawMaterial).where(RawMaterial.owner_email == owner_email))
        .scalars()
        .all()
    )
    product_map = {product.name: product for product in products}
    material_map = {material.name: material for material in materials}

    recipes = {
        "Kit CocadaBoa - 4 unidades": [
            ("Leite condensado", 2, "lata"),
            ("Coco ralado", 1, "kg"),
            ("Caixa kraft", 1, "unid"),
            ("Etiqueta personalizada", 1, "unid"),
        ],
        "Kit CocadaBoa - 8 unidades": [
            ("Leite condensado", 4, "lata"),
            ("Coco ralado", 2, "kg"),
            ("Caixa kraft", 2, "unid"),
            ("Etiqueta personalizada", 2, "unid"),
        ],
        "Kit CocadaBoa - 12 unidades": [
            ("Leite condensado", 6, "lata"),
            ("Coco ralado", 3, "kg"),
            ("Caixa kraft", 3, "unid"),
            ("Etiqueta personalizada", 3, "unid"),
        ],
        "Bolo de Coco Tradicional": [
            ("Leite condensado", 3, "lata"),
            ("Coco ralado", 2, "kg"),
            ("Chocolate 70% cacau", 1, "kg"),
            ("Papel manteiga", 5, "unid"),
        ],
    }

    for product_name, items in recipes.items():
        product = product_map.get(product_name)
        if product is None:
            continue
        if db.execute(
            select(ProductIngredient).where(ProductIngredient.product_id == product.id)
        ).first():
            continue
        for material_name, qty, unit in items:
            material = material_map.get(material_name)
            if material is None:
                continue
            db.add(
                ProductIngredient(
                    product_id=product.id,
                    raw_material_id=material.id,
                    quantity=qty,
                    unit=unit,
                )
            )
    db.commit()


def _seed_purchases(db: Session) -> None:
    owner_email = "admin@cocadaboa.local"
    materials = (
        db.execute(select(RawMaterial).where(RawMaterial.owner_email == owner_email))
        .scalars()
        .all()
    )
    if not materials:
        return
    if db.execute(select(Purchase).where(Purchase.owner_email == owner_email)).first():
        return
    suppliers = (
        db.execute(select(Supplier).where(Supplier.owner_email == owner_email))
        .scalars()
        .all()
    )
    platform_suppliers = [
        s for s in suppliers if s.supplier_type == SupplierType.PLATFORM
    ]
    external_supplier = next(
        (s for s in suppliers if s.supplier_type == SupplierType.EXTERNAL), None
    )
    if not suppliers:
        return

    def _create_purchase(
        supplier: Supplier, items: list[RawMaterial], created_at: datetime
    ) -> None:
        purchase = Purchase(
            owner_email=owner_email,
            supplier_id=supplier.id,
            supplier_name=supplier.name,
            status=PurchaseStatus.RECEIVED,
            total_cents=0,
            created_at=created_at,
            updated_at=created_at,
        )
        db.add(purchase)
        db.flush()
        total_cents = 0
        for material in items:
            qty = 3
            total_cents += qty * material.cost_cents
            db.add(
                PurchaseItem(
                    purchase_id=purchase.id,
                    raw_material_id=material.id,
                    quantity=qty,
                    unit_cost_cents=material.cost_cents,
                )
            )
            material.stock_qty += qty
        purchase.total_cents = total_cents

    now = datetime.now(UTC)
    if platform_suppliers:
        _create_purchase(platform_suppliers[0], materials[:3], now - timedelta(days=3))
    if len(platform_suppliers) > 1:
        _create_purchase(platform_suppliers[1], materials[3:5], now - timedelta(days=2))
    if external_supplier is not None:
        _create_purchase(external_supplier, materials[-2:], now - timedelta(days=1))
    db.commit()

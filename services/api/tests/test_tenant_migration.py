from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from alembic import command
from app.api.businesses import create_business
from app.core.config import get_settings
from app.models.business import BusinessRole, MembershipStatus
from app.schemas.business import BusinessCreate


def test_tenant_migrations_backfill_legacy_seller_and_order(tmp_path, monkeypatch):
    api_dir = Path(__file__).resolve().parents[1]
    database_path = tmp_path / "legacy.sqlite"
    database_url = f"sqlite:///{database_path.as_posix()}"
    monkeypatch.chdir(api_dir)
    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()

    config = Config(str(api_dir / "alembic.ini"))
    command.upgrade(config, "20261227_01_local_password_auth")

    user_id = str(uuid.uuid4())
    profile_id = str(uuid.uuid4())
    product_id = str(uuid.uuid4())
    service_product_id = str(uuid.uuid4())
    stock_id = str(uuid.uuid4())
    order_id = str(uuid.uuid4())
    order_item_id = str(uuid.uuid4())
    now = datetime.now(UTC).isoformat()
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users "
                "(id, google_sub, email, name, role, created_at, updated_at, "
                "region, password_hash, token_version) "
                "VALUES (:id, :sub, :email, :name, 'admin', :now, :now, NULL, NULL, 0)"
            ),
            {
                "id": user_id,
                "sub": f"legacy:{user_id}",
                "email": "owner@example.test",
                "name": "Proprietária",
                "now": now,
            },
        )
        connection.execute(
            text(
                "INSERT INTO admin_profiles "
                "(id, created_at, updated_at, user_id, owner_email, business_name, "
                "contact_name, phone, address_line, city, state, postal_code, "
                "cpf_cnpj, "
                "pix_key, bank_name, bank_agency, bank_account) VALUES "
                "(:id, :now, :now, :user_id, :email, :business_name, 'Dona Sol', "
                "'0000000000', 'Rua A, 1', 'Ilhéus', 'BA', '45600-000', "
                "'00000000000', 'owner@example.test', 'Banco Exemplo', '0001', '123-4')"
            ),
            {
                "id": profile_id,
                "now": now,
                "user_id": user_id,
                "email": "owner@example.test",
                "business_name": "Loja do Sol",
            },
        )
        connection.execute(
            text(
                "INSERT INTO products "
                "(id, kind, name, description, price_cents, is_active, "
                "default_workflow_template, created_at, updated_at, owner_email, "
                "image_urls, video_urls, category, featured) VALUES "
                "(:id, 'product', 'Bolo de Sol', NULL, 1500, 1, '[]', :now, :now, "
                ":email, '[]', '[]', 'Bolos', 0)"
            ),
            {
                "id": product_id,
                "now": now,
                "email": "owner@example.test",
            },
        )
        connection.execute(
            text(
                "INSERT INTO products "
                "(id, kind, name, description, price_cents, is_active, "
                "default_workflow_template, created_at, updated_at, owner_email, "
                "image_urls, video_urls, category, featured) VALUES "
                "(:id, 'service', 'Visita antiga', NULL, 5000, 1, '[]', :now, :now, "
                ":email, '[]', '[]', 'Serviços', 0)"
            ),
            {
                "id": service_product_id,
                "now": now,
                "email": "owner@example.test",
            },
        )
        connection.execute(
            text(
                "INSERT INTO product_stocks "
                "(id, created_at, updated_at, product_id, owner_email, quantity, "
                "min_quantity) VALUES (:id, :now, :now, :product_id, :email, 5, 1)"
            ),
            {
                "id": stock_id,
                "now": now,
                "product_id": product_id,
                "email": "owner@example.test",
            },
        )
        connection.execute(
            text(
                "INSERT INTO orders "
                "(id, user_id, status, total_cents, created_at, updated_at, "
                "delivery_method, payment_plan, shipping_address) VALUES "
                "(:id, :user_id, 'CREATED', 1500, :now, :now, 'pickup', "
                "'pix_full', NULL)"
            ),
            {"id": order_id, "user_id": user_id, "now": now},
        )
        connection.execute(
            text(
                "INSERT INTO order_items "
                "(id, order_id, product_id, quantity, unit_price_cents) "
                "VALUES (:id, :order_id, :product_id, 1, 1500)"
            ),
            {
                "id": order_item_id,
                "order_id": order_id,
                "product_id": product_id,
            },
        )

    get_settings.cache_clear()
    command.upgrade(config, "head")
    with engine.connect() as connection:
        business = connection.execute(
            text("SELECT id, slug, default_currency FROM businesses")
        ).one()
        member = connection.execute(
            text("SELECT user_id, role, status FROM business_members")
        ).one()
        product = connection.execute(
            text("SELECT business_id, currency FROM products WHERE id = :id"),
            {"id": product_id},
        ).one()
        service_product = connection.execute(
            text("SELECT kind, duration_minutes FROM products WHERE id = :id"),
            {"id": service_product_id},
        ).one()
        order = connection.execute(
            text("SELECT business_id, currency FROM orders WHERE id = :id"),
            {"id": order_id},
        ).one()
        item = connection.execute(
            text(
                "SELECT name_snapshot, currency, stock_reserved "
                "FROM order_items WHERE id = :id"
            ),
            {"id": order_item_id},
        ).one()
        movement = connection.execute(
            text(
                "SELECT movement_type, quantity_delta FROM inventory_movements "
                "WHERE product_id = :id"
            ),
            {"id": product_id},
        ).one()

    assert business.slug == "loja-do-sol"
    assert business.default_currency == "BRL"
    assert member == (user_id, "owner", "active")
    assert product == (business.id, "BRL")
    assert service_product == ("service", 60)
    assert order == (business.id, "BRL")
    assert item == ("Bolo de Sol", "BRL", 0)
    assert movement == ("legacy_balance", 5)

    new_owner_id = str(uuid.uuid4())
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users "
                "(id, google_sub, email, name, role, created_at, updated_at, "
                "region, password_hash, token_version) "
                "VALUES (:id, :sub, :email, :name, 'customer', :now, :now, "
                "NULL, NULL, 0)"
            ),
            {
                "id": new_owner_id,
                "sub": f"test:{new_owner_id}",
                "email": "new-owner@example.test",
                "name": "Nova pessoa",
                "now": now,
            },
        )

    with Session(engine) as session:
        created = create_business(
            BusinessCreate(public_name="Novo negÃ³cio"),
            SimpleNamespace(id=new_owner_id),
            session,
        )
        persisted_membership = session.execute(
            text(
                "SELECT role, status FROM business_members "
                "WHERE business_id = :business_id"
            ),
            {"business_id": created.id},
        ).one()

    assert created.member_role == BusinessRole.OWNER
    assert created.membership_status == MembershipStatus.ACTIVE
    assert persisted_membership == ("owner", "active")
    engine.dispose()
    get_settings.cache_clear()

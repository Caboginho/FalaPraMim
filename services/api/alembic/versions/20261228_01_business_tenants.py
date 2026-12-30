"""add tenant foundation and immutable order-line snapshots"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op
from app.core.identifiers import make_slug

revision = "20261228_01_business_tenants"
down_revision = "20261227_01_local_password_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "businesses",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("public_name", sa.String(length=255), nullable=False),
        sa.Column("legal_name", sa.String(length=255), nullable=True),
        sa.Column("tax_country", sa.String(length=2), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("default_currency", sa.String(length=3), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("legacy_admin_profile_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"], ["users.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["legacy_admin_profile_id"],
            ["admin_profiles.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
        sa.UniqueConstraint("legacy_admin_profile_id"),
    )
    op.create_index(
        "ix_businesses_created_by_user_id", "businesses", ["created_by_user_id"]
    )
    op.create_table(
        "business_members",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("business_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=7), nullable=False),
        sa.Column("status", sa.String(length=9), nullable=False),
        sa.Column("invited_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "role IN ('owner', 'manager', 'worker', 'courier', 'finance')",
            name="business_role",
        ),
        sa.CheckConstraint(
            "status IN ('invited', 'active', 'suspended')",
            name="membership_status",
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["invited_by_user_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "user_id", name="uq_business_member_user"),
    )
    op.create_index(
        "ix_business_members_business_id", "business_members", ["business_id"]
    )
    op.create_index("ix_business_members_user_id", "business_members", ["user_id"])

    profiles = sa.table(
        "admin_profiles",
        sa.column("id", sa.String()),
        sa.column("user_id", sa.String()),
        sa.column("owner_email", sa.String()),
        sa.column("business_name", sa.String()),
    )
    businesses = sa.table(
        "businesses",
        sa.column("id", sa.String()),
        sa.column("slug", sa.String()),
        sa.column("public_name", sa.String()),
        sa.column("tax_country", sa.String()),
        sa.column("timezone", sa.String()),
        sa.column("default_currency", sa.String()),
        sa.column("status", sa.String()),
        sa.column("created_by_user_id", sa.String()),
        sa.column("legacy_admin_profile_id", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    members = sa.table(
        "business_members",
        sa.column("id", sa.String()),
        sa.column("business_id", sa.String()),
        sa.column("user_id", sa.String()),
        sa.column("role", sa.String()),
        sa.column("status", sa.String()),
        sa.column("accepted_at", sa.DateTime(timezone=True)),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )

    bind = op.get_bind()
    now = datetime.now(UTC)
    used_slugs: set[str] = set()
    business_by_profile: dict[str, str] = {}
    for profile in bind.execute(sa.select(profiles)).mappings():
        base = make_slug(profile["business_name"])
        slug = base
        suffix = 2
        while slug in used_slugs:
            slug = f"{base[:72 - len(str(suffix))]}-{suffix}"
            suffix += 1
        used_slugs.add(slug)
        business_id = str(uuid.uuid4())
        business_by_profile[profile["id"]] = business_id
        bind.execute(
            sa.insert(businesses).values(
                id=business_id,
                slug=slug,
                public_name=profile["business_name"],
                tax_country="BR",
                timezone="America/Bahia",
                default_currency="BRL",
                status="active",
                created_by_user_id=profile["user_id"],
                legacy_admin_profile_id=profile["id"],
                created_at=now,
                updated_at=now,
            )
        )
        bind.execute(
            sa.insert(members).values(
                id=str(uuid.uuid4()),
                business_id=business_id,
                user_id=profile["user_id"],
                role="owner",
                status="active",
                accepted_at=now,
                created_at=now,
                updated_at=now,
            )
        )

    with op.batch_alter_table("products") as batch:
        batch.add_column(
            sa.Column("business_id", sa.String(length=36), nullable=True)
        )
        batch.add_column(
            sa.Column(
                "currency", sa.String(length=3), nullable=False, server_default="BRL"
            )
        )
        batch.create_foreign_key(
            "fk_products_business_id_businesses",
            "businesses",
            ["business_id"],
            ["id"],
            ondelete="RESTRICT",
        )
    op.create_index("ix_products_business_id", "products", ["business_id"])

    profile_business_by_owner = {
        profile["owner_email"]: business_by_profile[profile["id"]]
        for profile in bind.execute(sa.select(profiles)).mappings()
    }
    for owner_email, business_id in profile_business_by_owner.items():
        bind.execute(
            sa.text(
                "UPDATE products SET business_id = :business_id "
                "WHERE owner_email = :owner_email AND business_id IS NULL"
            ),
            {"business_id": business_id, "owner_email": owner_email},
        )

    with op.batch_alter_table("orders") as batch:
        batch.add_column(
            sa.Column("business_id", sa.String(length=36), nullable=True)
        )
        batch.add_column(
            sa.Column(
                "currency", sa.String(length=3), nullable=False, server_default="BRL"
            )
        )
        batch.create_foreign_key(
            "fk_orders_business_id_businesses",
            "businesses",
            ["business_id"],
            ["id"],
            ondelete="RESTRICT",
        )
    op.create_index("ix_orders_business_id", "orders", ["business_id"])

    op.add_column("order_items", sa.Column("name_snapshot", sa.String(length=255)))
    op.add_column(
        "order_items",
        sa.Column(
            "currency", sa.String(length=3), nullable=False, server_default="BRL"
        ),
    )
    bind.execute(
        sa.text(
            "UPDATE order_items SET name_snapshot = ("
            "SELECT products.name FROM products "
            "WHERE products.id = order_items.product_id) "
            "WHERE name_snapshot IS NULL"
        )
    )
    bind.execute(
        sa.text(
            "UPDATE orders SET business_id = ("
            "SELECT MIN(products.business_id) FROM order_items "
            "JOIN products ON products.id = order_items.product_id "
            "WHERE order_items.order_id = orders.id "
            "HAVING COUNT(DISTINCT products.business_id) = 1) "
            "WHERE business_id IS NULL"
        )
    )
    with op.batch_alter_table("order_items") as batch:
        batch.alter_column(
            "name_snapshot",
            existing_type=sa.String(length=255),
            nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("order_items") as batch:
        batch.drop_column("currency")
        batch.drop_column("name_snapshot")
    op.drop_index("ix_orders_business_id", table_name="orders")
    with op.batch_alter_table("orders") as batch:
        batch.drop_constraint("fk_orders_business_id_businesses", type_="foreignkey")
        batch.drop_column("currency")
        batch.drop_column("business_id")
    op.drop_index("ix_products_business_id", table_name="products")
    with op.batch_alter_table("products") as batch:
        batch.drop_constraint("fk_products_business_id_businesses", type_="foreignkey")
        batch.drop_column("currency")
        batch.drop_column("business_id")
    op.drop_index("ix_business_members_user_id", table_name="business_members")
    op.drop_index("ix_business_members_business_id", table_name="business_members")
    op.drop_table("business_members")
    op.drop_index("ix_businesses_created_by_user_id", table_name="businesses")
    op.drop_table("businesses")

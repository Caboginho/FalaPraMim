"""admin profile and inventory entities

Revision ID: 20260125_01_admin_inventory
Revises: 20260124_03_product_media
Create Date: 2026-01-25 09:00:00.000000
"""

import sqlalchemy as sa

from alembic import op

revision = "20260125_01_admin_inventory"
down_revision = "20260124_03_product_media"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("region", sa.String(length=50), nullable=True))
    op.add_column(
        "products", sa.Column("category", sa.String(length=100), nullable=True)
    )
    op.add_column(
        "products",
        sa.Column(
            "featured",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )
    op.create_table(
        "admin_profiles",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("owner_email", sa.String(length=255), nullable=False),
        sa.Column("business_name", sa.String(length=255), nullable=False),
        sa.Column("contact_name", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=50), nullable=False),
        sa.Column("address_line", sa.String(length=255), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=False),
        sa.Column("state", sa.String(length=50), nullable=False),
        sa.Column("postal_code", sa.String(length=20), nullable=False),
        sa.Column("cpf_cnpj", sa.String(length=30), nullable=False),
        sa.Column("pix_key", sa.String(length=120), nullable=False),
        sa.Column("bank_name", sa.String(length=120), nullable=False),
        sa.Column("bank_agency", sa.String(length=30), nullable=False),
        sa.Column("bank_account", sa.String(length=40), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index(
        op.f("ix_admin_profiles_owner_email"),
        "admin_profiles",
        ["owner_email"],
        unique=False,
    )
    op.create_table(
        "product_stocks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("product_id", sa.String(length=36), nullable=False),
        sa.Column("owner_email", sa.String(length=255), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("min_quantity", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id"),
    )
    op.create_index(
        op.f("ix_product_stocks_owner_email"),
        "product_stocks",
        ["owner_email"],
        unique=False,
    )
    op.create_table(
        "raw_materials",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("owner_email", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("unit", sa.String(length=50), nullable=False),
        sa.Column("stock_qty", sa.Integer(), nullable=False),
        sa.Column("min_stock_qty", sa.Integer(), nullable=False),
        sa.Column("cost_cents", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_raw_materials_owner_email"),
        "raw_materials",
        ["owner_email"],
        unique=False,
    )
    op.create_table(
        "purchases",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("owner_email", sa.String(length=255), nullable=False),
        sa.Column("supplier_name", sa.String(length=255), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "REQUESTED",
                "RECEIVED",
                "CANCELED",
                name="purchase_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("total_cents", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_purchases_owner_email"), "purchases", ["owner_email"], unique=False
    )
    op.create_table(
        "purchase_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("purchase_id", sa.String(length=36), nullable=False),
        sa.Column("raw_material_id", sa.String(length=36), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_cost_cents", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["purchase_id"], ["purchases.id"]),
        sa.ForeignKeyConstraint(["raw_material_id"], ["raw_materials.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("purchase_items")
    op.drop_index(op.f("ix_purchases_owner_email"), table_name="purchases")
    op.drop_table("purchases")
    op.drop_index(op.f("ix_raw_materials_owner_email"), table_name="raw_materials")
    op.drop_table("raw_materials")
    op.drop_index(op.f("ix_product_stocks_owner_email"), table_name="product_stocks")
    op.drop_table("product_stocks")
    op.drop_index(op.f("ix_admin_profiles_owner_email"), table_name="admin_profiles")
    op.drop_table("admin_profiles")
    op.drop_column("products", "featured")
    op.drop_column("products", "category")
    op.drop_column("users", "region")

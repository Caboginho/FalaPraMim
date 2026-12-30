"""add suppliers, product ingredients, purchase attachments

Revision ID: 20260126_01_supply_chain
Revises: 20260125_02_order_delivery
Create Date: 2026-01-26 10:30:00.000000
"""

import sqlalchemy as sa

from alembic import op

revision = "20260126_01_supply_chain"
down_revision = "20260125_02_order_delivery"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "suppliers",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_email", sa.String(length=255), nullable=False),
        sa.Column(
            "supplier_type",
            sa.Enum(
                "platform",
                "external",
                name="supplier_type",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("contact_name", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=50), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("tax_id", sa.String(length=50), nullable=True),
        sa.Column("address_line", sa.String(length=255), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=50), nullable=True),
        sa.Column("postal_code", sa.String(length=20), nullable=True),
        sa.Column("pix_key", sa.String(length=255), nullable=True),
        sa.Column("bank_name", sa.String(length=100), nullable=True),
        sa.Column("bank_agency", sa.String(length=50), nullable=True),
        sa.Column("bank_account", sa.String(length=50), nullable=True),
        sa.Column("admin_profile_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["admin_profile_id"], ["admin_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_suppliers_owner_email", "suppliers", ["owner_email"])

    op.create_table(
        "product_ingredients",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("product_id", sa.String(length=36), nullable=False),
        sa.Column("raw_material_id", sa.String(length=36), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit", sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.ForeignKeyConstraint(["raw_material_id"], ["raw_materials.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "product_id", "raw_material_id", name="uq_product_raw_material"
        ),
    )

    op.create_table(
        "purchase_attachments",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("purchase_id", sa.String(length=36), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("file_path", sa.String(length=255), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["purchase_id"], ["purchases.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    with op.batch_alter_table("raw_materials") as batch_op:
        batch_op.add_column(
            sa.Column("supplier_id", sa.String(length=36), nullable=True)
        )
        batch_op.add_column(
            sa.Column("source_product_id", sa.String(length=36), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_raw_materials_supplier",
            "suppliers",
            ["supplier_id"],
            ["id"],
        )
        batch_op.create_foreign_key(
            "fk_raw_materials_source_product",
            "products",
            ["source_product_id"],
            ["id"],
        )

    with op.batch_alter_table("purchases") as batch_op:
        batch_op.add_column(
            sa.Column("supplier_id", sa.String(length=36), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_purchases_supplier",
            "suppliers",
            ["supplier_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("purchases") as batch_op:
        batch_op.drop_constraint("fk_purchases_supplier", type_="foreignkey")
        batch_op.drop_column("supplier_id")

    with op.batch_alter_table("raw_materials") as batch_op:
        batch_op.drop_constraint("fk_raw_materials_source_product", type_="foreignkey")
        batch_op.drop_constraint("fk_raw_materials_supplier", type_="foreignkey")
        batch_op.drop_column("source_product_id")
        batch_op.drop_column("supplier_id")

    op.drop_table("purchase_attachments")
    op.drop_table("product_ingredients")
    op.drop_index("ix_suppliers_owner_email", table_name="suppliers")
    op.drop_table("suppliers")

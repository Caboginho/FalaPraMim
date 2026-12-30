"""add product owner email

Revision ID: 20260124_02_product_owner_email
Revises: 20260124_01
Create Date: 2026-01-24 14:00:00.000000

"""

import sqlalchemy as sa

from alembic import op  # type: ignore[attr-defined]

revision = "20260124_02_product_owner_email"
down_revision = "20260124_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("owner_email", sa.String(length=255)))
    op.create_index("ix_products_owner_email", "products", ["owner_email"])


def downgrade() -> None:
    op.drop_index("ix_products_owner_email", table_name="products")
    op.drop_column("products", "owner_email")

"""add order delivery and payment fields

Revision ID: 20260125_02_order_delivery
Revises: 20260125_01_admin_inventory
Create Date: 2026-01-25 19:20:00.000000
"""

import sqlalchemy as sa

from alembic import op

revision = "20260125_02_order_delivery"
down_revision = "20260125_01_admin_inventory"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "orders",
        sa.Column(
            "delivery_method",
            sa.String(length=20),
            nullable=False,
            server_default="pickup",
        ),
    )
    op.add_column(
        "orders",
        sa.Column(
            "payment_plan",
            sa.String(length=30),
            nullable=False,
            server_default="pix_full",
        ),
    )
    op.add_column(
        "orders",
        sa.Column("shipping_address", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("orders", "shipping_address")
    op.drop_column("orders", "payment_plan")
    op.drop_column("orders", "delivery_method")

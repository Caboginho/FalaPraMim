"""add idempotent checkout and auditable stock reservations"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision = "20261228_02_inventory_reservations"
down_revision = "20261228_01_business_tenants"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    negative_stock = bind.execute(
        sa.text("SELECT COUNT(*) FROM product_stocks WHERE quantity < 0")
    ).scalar_one()
    if negative_stock:
        raise RuntimeError(
            "Migration blocked: negative product stock must be reconciled first"
        )

    with op.batch_alter_table("product_stocks") as batch:
        batch.add_column(
            sa.Column(
                "reserved_quantity",
                sa.Integer(),
                nullable=False,
                server_default="0",
            )
        )
        batch.create_check_constraint(
            "ck_product_stock_quantity_nonnegative", "quantity >= 0"
        )
        batch.create_check_constraint(
            "ck_product_stock_reservation_bounds",
            "reserved_quantity >= 0 AND reserved_quantity <= quantity",
        )

    with op.batch_alter_table("order_items") as batch:
        batch.add_column(
            sa.Column(
                "stock_reserved",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )
        batch.add_column(
            sa.Column(
                "stock_consumed",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )

    with op.batch_alter_table("orders") as batch:
        batch.add_column(sa.Column("idempotency_key", sa.String(length=120)))
        batch.add_column(sa.Column("request_fingerprint", sa.String(length=64)))
        batch.add_column(
            sa.Column("reservation_expires_at", sa.DateTime(timezone=True))
        )
        batch.create_unique_constraint(
            "uq_order_user_idempotency", ["user_id", "idempotency_key"]
        )

    op.create_table(
        "inventory_movements",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("business_id", sa.String(length=36), nullable=True),
        sa.Column("product_id", sa.String(length=36), nullable=False),
        sa.Column("order_item_id", sa.String(length=36), nullable=True),
        sa.Column("movement_type", sa.String(length=30), nullable=False),
        sa.Column("quantity_delta", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reserved_delta", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("actor_user_id", sa.String(length=36), nullable=True),
        sa.Column("idempotency_key", sa.String(length=160), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "quantity_delta != 0 OR reserved_delta != 0",
            name="ck_inventory_movement_nonzero",
        ),
        sa.ForeignKeyConstraint(
            ["business_id"], ["businesses.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["product_id"], ["products.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["order_item_id"], ["order_items.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index(
        "ix_inventory_movements_business_id", "inventory_movements", ["business_id"]
    )
    op.create_index(
        "ix_inventory_movements_product_id", "inventory_movements", ["product_id"]
    )
    op.create_index(
        "ix_inventory_movements_order_item_id",
        "inventory_movements",
        ["order_item_id"],
    )

    stocks = sa.table(
        "product_stocks",
        sa.column("id", sa.String()),
        sa.column("product_id", sa.String()),
        sa.column("quantity", sa.Integer()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    products = sa.table(
        "products",
        sa.column("id", sa.String()),
        sa.column("business_id", sa.String()),
    )
    movements = sa.table(
        "inventory_movements",
        sa.column("id", sa.String()),
        sa.column("business_id", sa.String()),
        sa.column("product_id", sa.String()),
        sa.column("movement_type", sa.String()),
        sa.column("quantity_delta", sa.Integer()),
        sa.column("reserved_delta", sa.Integer()),
        sa.column("idempotency_key", sa.String()),
        sa.column("reason", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    rows = bind.execute(
        sa.select(stocks.c.id, stocks.c.product_id, stocks.c.quantity)
        .where(stocks.c.quantity > 0)
    ).all()
    business_by_product = dict(
        bind.execute(sa.select(products.c.id, products.c.business_id)).all()
    )
    now = datetime.now(UTC)
    for stock_id, product_id, quantity in rows:
        bind.execute(
            sa.insert(movements).values(
                id=str(uuid.uuid4()),
                business_id=business_by_product.get(product_id),
                product_id=product_id,
                movement_type="legacy_balance",
                quantity_delta=quantity,
                reserved_delta=0,
                idempotency_key=f"legacy-stock-{stock_id}",
                reason="Saldo inicial migrado do estoque anterior",
                created_at=now,
            )
        )


def downgrade() -> None:
    op.drop_index(
        "ix_inventory_movements_order_item_id", table_name="inventory_movements"
    )
    op.drop_index(
        "ix_inventory_movements_product_id", table_name="inventory_movements"
    )
    op.drop_index(
        "ix_inventory_movements_business_id", table_name="inventory_movements"
    )
    op.drop_table("inventory_movements")
    with op.batch_alter_table("orders") as batch:
        batch.drop_constraint("uq_order_user_idempotency", type_="unique")
        batch.drop_column("reservation_expires_at")
        batch.drop_column("request_fingerprint")
        batch.drop_column("idempotency_key")
    with op.batch_alter_table("order_items") as batch:
        batch.drop_column("stock_consumed")
        batch.drop_column("stock_reserved")
    with op.batch_alter_table("product_stocks") as batch:
        batch.drop_constraint(
            "ck_product_stock_reservation_bounds", type_="check"
        )
        batch.drop_constraint("ck_product_stock_quantity_nonnegative", type_="check")
        batch.drop_column("reserved_quantity")

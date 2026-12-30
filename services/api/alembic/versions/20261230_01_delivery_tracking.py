"""add delivery assignment and current GPS point

Revision ID: 20261230_01_delivery_tracking
Revises: 20261229_01_service_booking
Create Date: 2026-12-30 20:00:00
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision = "20261230_01_delivery_tracking"
down_revision = "20261229_01_service_booking"
branch_labels = None
depends_on = None

_DELIVERY_STATUSES = (
    "REQUESTED",
    "ASSIGNED",
    "ACCEPTED",
    "PICKED_UP",
    "IN_TRANSIT",
    "DELIVERED",
    "FAILED",
    "CANCELED",
)


def _status_enum(name: str) -> sa.Enum:
    return sa.Enum(
        *_DELIVERY_STATUSES,
        name=name,
        native_enum=False,
        create_constraint=True,
    )


def upgrade() -> None:
    op.create_table(
        "deliveries",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("order_id", sa.String(length=36), nullable=False),
        sa.Column("business_id", sa.String(length=36), nullable=False),
        sa.Column("courier_user_id", sa.String(length=36), nullable=True),
        sa.Column("status", _status_enum("delivery_status"), nullable=False),
        sa.Column("current_latitude", sa.Float(), nullable=True),
        sa.Column("current_longitude", sa.Float(), nullable=True),
        sa.Column("location_accuracy_meters", sa.Float(), nullable=True),
        sa.Column("location_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("location_consent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "current_latitude IS NULL OR current_latitude BETWEEN -90 AND 90",
            name="ck_delivery_latitude_range",
        ),
        sa.CheckConstraint(
            "current_longitude IS NULL OR current_longitude BETWEEN -180 AND 180",
            name="ck_delivery_longitude_range",
        ),
        sa.CheckConstraint(
            "location_accuracy_meters IS NULL OR location_accuracy_meters >= 0",
            name="ck_delivery_accuracy_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["business_id"], ["businesses.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["courier_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_id", name="uq_delivery_order"),
    )
    op.create_index("ix_deliveries_business_id", "deliveries", ["business_id"])
    op.create_index("ix_deliveries_courier_user_id", "deliveries", ["courier_user_id"])
    op.create_index(
        "ix_deliveries_courier_status",
        "deliveries",
        ["courier_user_id", "status"],
    )

    op.create_table(
        "delivery_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("delivery_id", sa.String(length=36), nullable=False),
        sa.Column("actor_user_id", sa.String(length=36), nullable=True),
        sa.Column("status", _status_enum("delivery_event_status"), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["delivery_id"], ["deliveries.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_delivery_events_delivery_created",
        "delivery_events",
        ["delivery_id", "created_at"],
    )

    now = datetime.now(UTC)
    existing_orders = op.get_bind().execute(
        sa.text(
            "SELECT id, business_id FROM orders "
            "WHERE lower(delivery_method) = 'shipping' AND business_id IS NOT NULL "
            "AND lower(status) NOT IN ('canceled', 'completed')"
        )
    )
    delivery_rows = []
    event_rows = []
    for order_id, business_id in existing_orders:
        delivery_id = str(uuid.uuid4())
        delivery_rows.append(
            {
                "id": delivery_id,
                "order_id": order_id,
                "business_id": business_id,
                "courier_user_id": None,
                "status": "REQUESTED",
                "current_latitude": None,
                "current_longitude": None,
                "location_accuracy_meters": None,
                "location_updated_at": None,
                "location_consent_at": None,
                "created_at": now,
                "updated_at": now,
            }
        )
        event_rows.append(
            {
                "id": str(uuid.uuid4()),
                "delivery_id": delivery_id,
                "actor_user_id": None,
                "status": "REQUESTED",
                "note": "Entrega anterior à ativação do rastreamento GPS",
                "created_at": now,
            }
        )
    if delivery_rows:
        op.bulk_insert(
            sa.table(
                "deliveries",
                sa.column("id", sa.String),
                sa.column("order_id", sa.String),
                sa.column("business_id", sa.String),
                sa.column("courier_user_id", sa.String),
                sa.column("status", sa.String),
                sa.column("current_latitude", sa.Float),
                sa.column("current_longitude", sa.Float),
                sa.column("location_accuracy_meters", sa.Float),
                sa.column("location_updated_at", sa.DateTime(timezone=True)),
                sa.column("location_consent_at", sa.DateTime(timezone=True)),
                sa.column("created_at", sa.DateTime(timezone=True)),
                sa.column("updated_at", sa.DateTime(timezone=True)),
            ),
            delivery_rows,
        )
        op.bulk_insert(
            sa.table(
                "delivery_events",
                sa.column("id", sa.String),
                sa.column("delivery_id", sa.String),
                sa.column("actor_user_id", sa.String),
                sa.column("status", sa.String),
                sa.column("note", sa.Text),
                sa.column("created_at", sa.DateTime(timezone=True)),
            ),
            event_rows,
        )


def downgrade() -> None:
    op.drop_index("ix_delivery_events_delivery_created", table_name="delivery_events")
    op.drop_table("delivery_events")
    op.drop_index("ix_deliveries_courier_status", table_name="deliveries")
    op.drop_index("ix_deliveries_courier_user_id", table_name="deliveries")
    op.drop_index("ix_deliveries_business_id", table_name="deliveries")
    op.drop_table("deliveries")

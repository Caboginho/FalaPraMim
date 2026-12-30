"""Add delivery quote, route and dispatch fields.

Revision ID: 20261230_03_delivery_quotes_dispatch
Revises: 20261230_02_delivery_backfill_states
Create Date: 2026-12-30
"""

import sqlalchemy as sa

from alembic import op

revision = "20261230_03_delivery_quotes_dispatch"
down_revision = "20261230_02_delivery_backfill_states"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("businesses", sa.Column("latitude", sa.Float(), nullable=True))
    op.add_column("businesses", sa.Column("longitude", sa.Float(), nullable=True))
    op.add_column(
        "businesses",
        sa.Column(
            "delivery_base_cents",
            sa.Integer(),
            nullable=False,
            server_default="500",
        ),
    )
    op.add_column(
        "businesses",
        sa.Column(
            "delivery_per_km_cents",
            sa.Integer(),
            nullable=False,
            server_default="200",
        ),
    )
    op.add_column(
        "businesses",
        sa.Column(
            "delivery_road_factor",
            sa.Float(),
            nullable=False,
            server_default="1.3",
        ),
    )
    op.add_column(
        "businesses",
        sa.Column(
            "delivery_average_speed_kmh",
            sa.Float(),
            nullable=False,
            server_default="25",
        ),
    )

    op.add_column("orders", sa.Column("shipping_latitude", sa.Float(), nullable=True))
    op.add_column("orders", sa.Column("shipping_longitude", sa.Float(), nullable=True))

    op.add_column("deliveries", sa.Column("dispatched_at", sa.DateTime(timezone=True)))
    op.add_column("deliveries", sa.Column("distance_km", sa.Float(), nullable=True))
    op.add_column(
        "deliveries",
        sa.Column("fee_cents", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column("deliveries", sa.Column("eta_minutes", sa.Integer(), nullable=True))
    op.add_column("deliveries", sa.Column("route_geometry", sa.Text(), nullable=True))
    op.add_column(
        "deliveries",
        sa.Column(
            "routing_source",
            sa.String(length=30),
            nullable=False,
            server_default="pending",
        ),
    )


def downgrade() -> None:
    op.drop_column("deliveries", "routing_source")
    op.drop_column("deliveries", "route_geometry")
    op.drop_column("deliveries", "eta_minutes")
    op.drop_column("deliveries", "fee_cents")
    op.drop_column("deliveries", "distance_km")
    op.drop_column("deliveries", "dispatched_at")
    op.drop_column("orders", "shipping_longitude")
    op.drop_column("orders", "shipping_latitude")
    op.drop_column("businesses", "delivery_average_speed_kmh")
    op.drop_column("businesses", "delivery_road_factor")
    op.drop_column("businesses", "delivery_per_km_cents")
    op.drop_column("businesses", "delivery_base_cents")
    op.drop_column("businesses", "longitude")
    op.drop_column("businesses", "latitude")

"""add business hours and transactional service appointments"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261229_01_service_booking"
down_revision = "20261228_02_inventory_reservations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("products") as batch:
        batch.add_column(sa.Column("duration_minutes", sa.Integer(), nullable=True))

    op.execute(
        "UPDATE products SET duration_minutes = 60 WHERE upper(kind) = 'SERVICE'"
    )

    with op.batch_alter_table("products") as batch:
        batch.create_check_constraint(
            "ck_product_service_duration",
            "(upper(kind) = 'SERVICE' AND duration_minutes BETWEEN 15 AND 480 "
            "AND duration_minutes % 15 = 0) OR "
            "(upper(kind) != 'SERVICE' AND duration_minutes IS NULL)",
        )

    op.create_table(
        "service_hours",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("business_id", sa.String(length=36), nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("opens_minute", sa.Integer(), nullable=False),
        sa.Column("closes_minute", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("weekday BETWEEN 0 AND 6", name="ck_service_hours_weekday"),
        sa.CheckConstraint(
            "opens_minute >= 0 AND opens_minute < closes_minute "
            "AND closes_minute <= 1440",
            name="ck_service_hours_window",
        ),
        sa.CheckConstraint(
            "opens_minute % 15 = 0 AND closes_minute % 15 = 0",
            name="ck_service_hours_quarter_hour",
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "weekday", name="uq_service_hours_weekday"),
    )
    op.create_index("ix_service_hours_business_id", "service_hours", ["business_id"])

    op.create_table(
        "service_appointments",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("business_id", sa.String(length=36), nullable=False),
        sa.Column("order_id", sa.String(length=36), nullable=False),
        sa.Column("product_id", sa.String(length=36), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=15), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("starts_at < ends_at", name="ck_service_appointment_range"),
        sa.CheckConstraint(
            "status IN ('pending_payment', 'confirmed', 'canceled', 'completed')",
            name="service_appointment_status",
        ),
        sa.ForeignKeyConstraint(
            ["business_id"], ["businesses.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_id"),
    )
    op.create_index(
        "ix_service_appointments_business_id", "service_appointments", ["business_id"]
    )
    op.create_index(
        "ix_service_appointments_business_start",
        "service_appointments",
        ["business_id", "starts_at"],
    )

    op.create_table(
        "service_appointment_slots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("business_id", sa.String(length=36), nullable=False),
        sa.Column("appointment_id", sa.String(length=36), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["appointment_id"], ["service_appointments.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "business_id", "starts_at", name="uq_service_slot_business_start"
        ),
    )
    op.create_index(
        "ix_service_appointment_slots_appointment",
        "service_appointment_slots",
        ["appointment_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_service_appointment_slots_appointment",
        table_name="service_appointment_slots",
    )
    op.drop_table("service_appointment_slots")
    op.drop_index(
        "ix_service_appointments_business_start", table_name="service_appointments"
    )
    op.drop_index(
        "ix_service_appointments_business_id", table_name="service_appointments"
    )
    op.drop_table("service_appointments")
    op.drop_index("ix_service_hours_business_id", table_name="service_hours")
    op.drop_table("service_hours")
    with op.batch_alter_table("products") as batch:
        batch.drop_constraint("ck_product_service_duration", type_="check")
        batch.drop_column("duration_minutes")

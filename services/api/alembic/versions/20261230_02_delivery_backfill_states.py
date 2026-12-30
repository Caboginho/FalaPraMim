"""align legacy delivery placeholders with terminal order states

Revision ID: 20261230_02_delivery_backfill_states
Revises: 20261230_01_delivery_tracking
Create Date: 2026-12-30 21:00:00
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision = "20261230_02_delivery_backfill_states"
down_revision = "20261230_01_delivery_tracking"
branch_labels = None
depends_on = None

_LEGACY_REQUEST_NOTE = "Entrega anterior à ativação do rastreamento GPS"
_CANCEL_NOTE = "Pedido já estava cancelado antes da ativação do rastreamento"


def upgrade() -> None:
    connection = op.get_bind()
    now = datetime.now(UTC)
    legacy_rows = list(
        connection.execute(
            sa.text(
                "SELECT d.id FROM deliveries d "
                "JOIN orders o ON o.id = d.order_id "
                "WHERE lower(o.status) = 'canceled' AND d.status = 'REQUESTED' "
                "AND d.courier_user_id IS NULL AND d.current_latitude IS NULL "
                "AND EXISTS (SELECT 1 FROM delivery_events e "
                "WHERE e.delivery_id = d.id AND e.actor_user_id IS NULL "
                "AND e.status = 'REQUESTED' AND e.note = :legacy_note)"
            ),
            {"legacy_note": _LEGACY_REQUEST_NOTE},
        ).scalars()
    )

    for delivery_id in legacy_rows:
        connection.execute(
            sa.text(
                "UPDATE deliveries SET status = 'CANCELED', updated_at = :now "
                "WHERE id = :delivery_id"
            ),
            {"now": now, "delivery_id": delivery_id},
        )
        connection.execute(
            sa.text(
                "INSERT INTO delivery_events "
                "(id, delivery_id, actor_user_id, status, note, created_at) "
                "VALUES (:id, :delivery_id, NULL, 'CANCELED', :note, :created_at)"
            ),
            {
                "id": str(uuid.uuid4()),
                "delivery_id": delivery_id,
                "note": _CANCEL_NOTE,
                "created_at": now,
            },
        )


def downgrade() -> None:
    connection = op.get_bind()
    rows = connection.execute(
        sa.text(
            "SELECT d.id, d.created_at FROM deliveries d "
            "JOIN delivery_events e ON e.delivery_id = d.id "
            "WHERE d.status = 'CANCELED' AND e.status = 'CANCELED' "
            "AND e.actor_user_id IS NULL AND e.note = :cancel_note "
            "AND d.courier_user_id IS NULL AND d.current_latitude IS NULL"
        ),
        {"cancel_note": _CANCEL_NOTE},
    ).all()
    for delivery_id, created_at in rows:
        connection.execute(
            sa.text(
                "DELETE FROM delivery_events WHERE delivery_id = :delivery_id "
                "AND actor_user_id IS NULL AND note = :cancel_note"
            ),
            {"delivery_id": delivery_id, "cancel_note": _CANCEL_NOTE},
        )
        connection.execute(
            sa.text(
                "UPDATE deliveries SET status = 'REQUESTED', updated_at = :created_at "
                "WHERE id = :delivery_id"
            ),
            {"created_at": created_at, "delivery_id": delivery_id},
        )

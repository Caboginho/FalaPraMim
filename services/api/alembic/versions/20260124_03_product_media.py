"""add product media urls

Revision ID: 20260124_03_product_media
Revises: 20260124_02_product_owner_email
Create Date: 2026-01-24 15:00:00.000000

"""

import sqlalchemy as sa

from alembic import op  # type: ignore[attr-defined]

revision = "20260124_03_product_media"
down_revision = "20260124_02_product_owner_email"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "products",
        sa.Column("image_urls", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "products",
        sa.Column("video_urls", sa.JSON(), nullable=False, server_default="[]"),
    )


def downgrade() -> None:
    op.drop_column("products", "video_urls")
    op.drop_column("products", "image_urls")

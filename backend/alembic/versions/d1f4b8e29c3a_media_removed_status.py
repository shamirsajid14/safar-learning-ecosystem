"""add removed status and removed_at column to media_objects for consent withdrawal

Revision ID: d1f4b8e29c3a
Revises: 7be40a2c19d5
Create Date: 2026-12-21 14:26:00.000000+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d1f4b8e29c3a"
down_revision: str | Sequence[str] | None = "7be40a2c19d5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "media_objects", sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.drop_constraint("ck_media_objects_status", "media_objects", type_="check")
    op.create_check_constraint(
        "ck_media_objects_status",
        "media_objects",
        "status IN ('pending', 'attached', 'abandoned', 'removed')",
    )


def downgrade() -> None:
    op.execute(sa.text("UPDATE media_objects SET status = 'abandoned' WHERE status = 'removed'"))
    op.drop_constraint("ck_media_objects_status", "media_objects", type_="check")
    op.create_check_constraint(
        "ck_media_objects_status",
        "media_objects",
        "status IN ('pending', 'attached', 'abandoned')",
    )
    op.drop_column("media_objects", "removed_at")

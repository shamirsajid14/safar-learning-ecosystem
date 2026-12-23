"""Track verified guardian deletion and durable S09 cleanup retries."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

from alembic import op

revision = "f4c19a26be73"
down_revision = "e4a6bd271c03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "deletion_requests",
        sa.Column("id", pg.UUID(), primary_key=True),
        sa.Column("owner_id", pg.UUID(), index=True),
        sa.Column("key_hash", sa.String(), unique=True, nullable=False),
        sa.Column("scope", sa.String(), nullable=False),
        sa.Column("child_ids", pg.ARRAY(pg.UUID()), nullable=False),
        sa.Column("status", sa.String(), nullable=False, index=True),
        sa.Column("retry_media", sa.Boolean(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT 1 FROM deletion_requests)")):
        raise RuntimeError("Preserve deletion receipts and outstanding cleanup before downgrade")
    op.drop_table("deletion_requests")

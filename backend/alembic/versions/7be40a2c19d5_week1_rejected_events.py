"""Persist rejected event counts when finalizing a Week 1 activity."""

import sqlalchemy as sa

from alembic import op

revision = "7be40a2c19d5"
down_revision = "c81f42d039a6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "activity_runs",
        sa.Column("week1_rejected_events", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("activity_runs", "week1_rejected_events")

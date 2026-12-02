"""Persist the trial order for resumable activity runs.

Revision ID: 5c1847b082f9
Revises: 92959b5fc007
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "5c1847b082f9"
down_revision = "92959b5fc007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "activity_runs",
        sa.Column("trial_order", postgresql.JSONB(none_as_null=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("activity_runs", "trial_order")

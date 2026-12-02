"""Store scoped idempotency keys for play starts.

Revision ID: aa91d04c38e2
Revises: 5c1847b082f9
"""

import sqlalchemy as sa

from alembic import op

revision = "aa91d04c38e2"
down_revision = "5c1847b082f9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("sessions", "activity_runs"):
        op.add_column(table, sa.Column("start_key_hash", sa.String(64), nullable=True))
        op.add_column(table, sa.Column("start_payload_hash", sa.String(64), nullable=True))
        op.create_unique_constraint(f"uq_{table}_start_key_hash", table, ["start_key_hash"])


def downgrade() -> None:
    for table in ("activity_runs", "sessions"):
        op.drop_constraint(f"uq_{table}_start_key_hash", table, type_="unique")
        op.drop_column(table, "start_payload_hash")
        op.drop_column(table, "start_key_hash")

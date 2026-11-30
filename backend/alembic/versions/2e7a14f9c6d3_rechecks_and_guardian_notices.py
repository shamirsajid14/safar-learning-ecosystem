"""rechecks and guardian notices

The 6-week re-check (decision log 2026-10-05) and learning-struggle notices for guardians.

Revision ID: 2e7a14f9c6d3
Revises: 1d6f03e8b5c2
Create Date: 2026-10-29 12:33:04.351467

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "2e7a14f9c6d3"
down_revision: str | None = "1d6f03e8b5c2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "guardian_notices",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("child_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("activity", sa.String(), nullable=False),
        sa.Column("area", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_guardian_notices_child_id"), "guardian_notices", ["child_id"], unique=False
    )
    op.create_table(
        "rechecks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("child_id", sa.UUID(), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_rechecks_child_id"), "rechecks", ["child_id"], unique=False)
    op.create_index(
        "ix_rechecks_one_open_per_child",
        "rechecks",
        ["child_id"],
        unique=True,
        postgresql_where=sa.text("completed_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_rechecks_one_open_per_child",
        table_name="rechecks",
        postgresql_where=sa.text("completed_at IS NULL"),
    )
    op.drop_index(op.f("ix_rechecks_child_id"), table_name="rechecks")
    op.drop_table("rechecks")
    op.drop_index(op.f("ix_guardian_notices_child_id"), table_name="guardian_notices")
    op.drop_table("guardian_notices")

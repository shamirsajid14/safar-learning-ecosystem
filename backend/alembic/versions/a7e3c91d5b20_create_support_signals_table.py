"""create support_signals table

Revision ID: a7e3c91d5b20
Revises: 35d78e387717
Create Date: 2026-10-19 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "a7e3c91d5b20"
down_revision: str | None = "35d78e387717"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "support_signals",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("child_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("origin", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("submitted_by", sa.UUID(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("reviewer_id", sa.UUID(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind IN ('speech_concern', 'sensory_need')", name="ck_support_signals_kind"
        ),
        sa.CheckConstraint(
            "origin IN ('guardian', 'teacher', 'therapist', 'app_pattern')",
            name="ck_support_signals_origin",
        ),
        sa.CheckConstraint(
            "status IN ('pending_review', 'confirmed', 'dismissed')",
            name="ck_support_signals_status",
        ),
        sa.CheckConstraint(
            "(kind = 'speech_concern' AND origin IN ('guardian', 'teacher')) OR "
            "(kind = 'sensory_need' AND origin IN ('guardian', 'therapist', 'app_pattern'))",
            name="ck_support_signals_kind_origin",
        ),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_support_signals_child_id"), "support_signals", ["child_id"], unique=False
    )
    op.create_index(op.f("ix_support_signals_kind"), "support_signals", ["kind"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_support_signals_kind"), table_name="support_signals")
    op.drop_index(op.f("ix_support_signals_child_id"), table_name="support_signals")
    op.drop_table("support_signals")

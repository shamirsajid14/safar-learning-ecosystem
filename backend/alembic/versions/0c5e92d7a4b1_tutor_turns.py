"""tutor turns: our own record of every tutor conversation

D8 (2026-10-26): the model provider keeps nothing, so this is the only transcript
(rule #7). Admin-readable only.

Revision ID: 0c5e92d7a4b1
Revises: f3a81b6d2c90
Create Date: 2026-10-29 12:24:09.676644

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0c5e92d7a4b1"
down_revision: str | None = "f3a81b6d2c90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tutor_turns",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("child_id", sa.UUID(), nullable=False),
        sa.Column("conversation_id", sa.UUID(), nullable=False),
        sa.Column("module", sa.String(), nullable=True),
        sa.Column("speaker", sa.String(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("language", sa.String(), nullable=False),
        sa.Column("handled_by", sa.String(), nullable=True),
        sa.Column("model", sa.String(), nullable=True),
        sa.Column("prompt_version", sa.String(), nullable=True),
        sa.Column("safety", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("speaker IN ('child', 'tutor')", name="ck_tutor_turns_speaker"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_tutor_turns_child_id"), "tutor_turns", ["child_id"], unique=False)
    op.create_index(
        op.f("ix_tutor_turns_conversation_id"), "tutor_turns", ["conversation_id"], unique=False
    )
    op.create_index(op.f("ix_tutor_turns_created_at"), "tutor_turns", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_tutor_turns_created_at"), table_name="tutor_turns")
    op.drop_index(op.f("ix_tutor_turns_conversation_id"), table_name="tutor_turns")
    op.drop_index(op.f("ix_tutor_turns_child_id"), table_name="tutor_turns")
    op.drop_table("tutor_turns")

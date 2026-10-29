"""tutor turn reviews: ratings from the adult trial of the tutor

Revision ID: 1d6f03e8b5c2
Revises: 0c5e92d7a4b1
Create Date: 2026-10-29 12:29:10.314629

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "1d6f03e8b5c2"
down_revision: str | None = "0c5e92d7a4b1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tutor_turns", sa.Column("review_rating", sa.SmallInteger(), nullable=True))
    op.add_column("tutor_turns", sa.Column("review_note", sa.Text(), nullable=True))
    op.add_column("tutor_turns", sa.Column("reviewed_by", sa.UUID(), nullable=True))
    op.add_column(
        "tutor_turns", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_foreign_key(
        "tutor_turns_reviewed_by_fkey", "tutor_turns", "users", ["reviewed_by"], ["id"]
    )
    op.create_check_constraint(
        "ck_tutor_turns_review_rating",
        "tutor_turns",
        "review_rating IS NULL OR review_rating BETWEEN 1 AND 5",
    )


def downgrade() -> None:
    op.drop_constraint("ck_tutor_turns_review_rating", "tutor_turns", type_="check")
    op.drop_constraint("tutor_turns_reviewed_by_fkey", "tutor_turns", type_="foreignkey")
    op.drop_column("tutor_turns", "reviewed_at")
    op.drop_column("tutor_turns", "reviewed_by")
    op.drop_column("tutor_turns", "review_note")
    op.drop_column("tutor_turns", "review_rating")

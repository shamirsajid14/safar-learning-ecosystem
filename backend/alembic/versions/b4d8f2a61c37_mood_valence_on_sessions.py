"""mood valence on sessions

sessions.mood_before / mood_after change from free strings to a -2..+2 valence
(2026-10-19 week-1 design: mood is session-level context, never a score). Existing
values that are already integers in range are kept; any other free-text mood ("calm",
"happy") has no defensible numeric mapping and becomes NULL.

Revision ID: b4d8f2a61c37
Revises: a7e3c91d5b20
Create Date: 2026-10-19 15:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b4d8f2a61c37"
down_revision: str | None = "a7e3c91d5b20"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COLUMNS = ("mood_before", "mood_after")


def upgrade() -> None:
    for column in COLUMNS:
        op.alter_column(
            "sessions",
            column,
            existing_type=sa.String(),
            type_=sa.SmallInteger(),
            existing_nullable=True,
            postgresql_using=(
                f"CASE WHEN {column} ~ '^-?[0-2]$' THEN {column}::smallint ELSE NULL END"
            ),
        )
        op.create_check_constraint(
            f"ck_sessions_{column}", "sessions", f"{column} IS NULL OR {column} BETWEEN -2 AND 2"
        )


def downgrade() -> None:
    for column in COLUMNS:
        op.drop_constraint(f"ck_sessions_{column}", "sessions", type_="check")
        op.alter_column(
            "sessions",
            column,
            existing_type=sa.SmallInteger(),
            type_=sa.String(),
            existing_nullable=True,
            postgresql_using=f"{column}::text",
        )

"""merge refresh tokens and child foreign keys

Revision ID: 92959b5fc007
Revises: 3f8b25a0d7e4, 7c4b2e9d1a35
Create Date: 2026-11-30 10:05:22.561810

Joins the two heads that branched from 2e7a14f9c6d3: refresh_tokens (3f8b25a0d7e4)
and the child foreign keys (7c4b2e9d1a35). No schema change of its own.
"""

from collections.abc import Sequence

revision: str = "92959b5fc007"
down_revision: str | Sequence[str] | None = ("3f8b25a0d7e4", "7c4b2e9d1a35")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

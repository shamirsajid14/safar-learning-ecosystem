"""event source provenance on signal_events

Decision log 2026-09-29: signal_events records whether an event came from a scripted
game ("game") or the tutor agent ("agent", with model + prompt_version). Every existing
row came from the client's POST /events/batch, so it is backfilled as "game".

Revision ID: e2f7a9c04d18
Revises: b4d8f2a61c37
Create Date: 2026-10-29 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e2f7a9c04d18"
down_revision: str | None = "b4d8f2a61c37"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "signal_events",
        sa.Column("source", sa.String(), server_default="game", nullable=False),
    )
    op.add_column("signal_events", sa.Column("model", sa.String(), nullable=True))
    op.add_column("signal_events", sa.Column("prompt_version", sa.String(), nullable=True))
    op.create_check_constraint(
        "ck_signal_events_source", "signal_events", "source IN ('game', 'agent')"
    )
    op.create_check_constraint(
        "ck_signal_events_agent_provenance",
        "signal_events",
        "(source = 'game' AND model IS NULL AND prompt_version IS NULL)"
        " OR (source = 'agent' AND model IS NOT NULL AND prompt_version IS NOT NULL)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_signal_events_agent_provenance", "signal_events", type_="check")
    op.drop_constraint("ck_signal_events_source", "signal_events", type_="check")
    op.drop_column("signal_events", "prompt_version")
    op.drop_column("signal_events", "model")
    op.drop_column("signal_events", "source")

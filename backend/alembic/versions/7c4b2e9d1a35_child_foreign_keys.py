"""child foreign keys

Adds the FK from ``child_id`` to ``children.id`` on the five tables that predate the
identity tables: signal_events, skill_scores, plans, sessions and week1_progress (open
blocker since 2026-09-29). Auth already checks on every client path that the child
exists; these constraints are defence in depth for everything else (scripts, the
internal "system" principal, future code).

ON DELETE CASCADE on all five. Deleting a ``children`` row is the parent data-delete
path, and none of these rows mean anything without their child: events, scores, plans,
sessions and week-1 progress are all that child's data. It also matches every
child-owned table added since (consents, safety_flags, media_objects, ...), and the
existing cascades (plans -> plan_modules, sessions -> activity_runs -> media_objects)
carry on from there. RESTRICT would make a guardian's delete request fail on the first
event row.

Orphan rows (a child_id with no ``children`` row) can't be linked to any child, so they
are counted, printed and deleted before the constraints go on. Deleting orphan plans
and sessions also removes their plan_modules / activity_runs through the existing
cascades. The downgrade drops the constraints only; deleted orphans are not restored.

Revision ID: 7c4b2e9d1a35
Revises: 2e7a14f9c6d3
Create Date: 2026-11-02 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "7c4b2e9d1a35"
down_revision: str | None = "2e7a14f9c6d3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES = ("signal_events", "skill_scores", "plans", "sessions", "week1_progress")


def _fk_name(table: str) -> str:
    return f"{table}_child_id_fkey"


def upgrade() -> None:
    conn = op.get_bind()
    for table in TABLES:
        orphan = (
            f"FROM {table} WHERE NOT EXISTS "
            f"(SELECT 1 FROM children c WHERE c.id = {table}.child_id)"
        )
        count = conn.execute(sa.text(f"SELECT count(*) {orphan}")).scalar_one()
        print(f"{table}: {count} orphan row(s) with no children row")
        if count:
            conn.execute(sa.text(f"DELETE {orphan}"))
            print(f"{table}: deleted {count} orphan row(s)")
        op.create_foreign_key(
            _fk_name(table), table, "children", ["child_id"], ["id"], ondelete="CASCADE"
        )


def downgrade() -> None:
    for table in reversed(TABLES):
        op.drop_constraint(_fk_name(table), table, type_="foreignkey")

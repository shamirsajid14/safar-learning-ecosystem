"""Record the guardian who submitted a school, leaving unknown origins private."""

import sqlalchemy as sa

from alembic import op

revision = "f51a728e6b39"
down_revision = "d1f4b8e29c3a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # A historical child link proves selection, not who originally entered the name.
    op.add_column(
        "schools",
        sa.Column(
            "submitted_by_guardian_id",
            sa.UUID(),
            sa.ForeignKey("guardians.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_schools_submitted_by_guardian_id", "schools", ["submitted_by_guardian_id"])


def downgrade() -> None:
    op.drop_index("ix_schools_submitted_by_guardian_id", table_name="schools")
    op.drop_column("schools", "submitted_by_guardian_id")

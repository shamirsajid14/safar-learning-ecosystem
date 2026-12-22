"""Clear speech reviews retained on removed audio before Task 4A."""

from alembic import op

revision = "e4a6bd271c03"
down_revision = "da6b9c2e10fe"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # A later consent grant cannot restore a previously withdrawn recording.
    op.execute("""
        UPDATE speech_attempts
        SET rating = NULL, reviewer_id = NULL, reviewed_at = NULL
        WHERE media_id IN (
            SELECT id FROM media_objects WHERE kind = 'audio' AND status = 'removed'
        )
        AND (rating IS NOT NULL OR reviewer_id IS NOT NULL OR reviewed_at IS NOT NULL)
        """)


def downgrade() -> None:
    # Consent withdrawal is permanent. There is no schema change to undo.
    pass

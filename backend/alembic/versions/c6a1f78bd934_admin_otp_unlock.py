"""Record OTP resets without deleting SMS request history or audit events."""

import sqlalchemy as sa

from alembic import op

revision = "c6a1f78bd934"
down_revision = "d1f4b8e29c3a"
branch_labels = None
depends_on = None

_actions = "'staff_created','staff_deactivated','safety_flag_reviewed','support_signal_reviewed'"


def _set_actions(actions: str) -> None:
    op.drop_constraint("ck_admin_actions_action", "admin_actions", type_="check")
    op.create_check_constraint("ck_admin_actions_action", "admin_actions", f"action IN ({actions})")


def upgrade() -> None:
    op.add_column("otp_codes", sa.Column("reset_at", sa.DateTime(timezone=True), nullable=True))
    _set_actions(_actions + ",'otp_unlocked'")


def downgrade() -> None:
    # Never discard audit history or accidentally reactivate invalidated codes.
    if op.get_bind().scalar(
        sa.text("SELECT EXISTS (SELECT 1 FROM admin_actions WHERE action = 'otp_unlocked')")
    ):
        raise RuntimeError("Cannot downgrade after an OTP unlock without losing audit history")
    _set_actions(_actions)
    op.drop_column("otp_codes", "reset_at")

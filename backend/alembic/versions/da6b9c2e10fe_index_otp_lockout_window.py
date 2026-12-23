"""Index the per-phone expiry window used to count and reset OTP failures."""

import sqlalchemy as sa

from alembic import op

revision = "da6b9c2e10fe"
down_revision = "a56e9a4bf820"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_otp_codes_unreset_phone_expiry",
        "otp_codes",
        ["phone", "expires_at"],
        postgresql_where=sa.text("reset_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_otp_codes_unreset_phone_expiry", table_name="otp_codes")

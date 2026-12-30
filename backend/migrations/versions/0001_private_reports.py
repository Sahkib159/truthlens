"""Create metadata-only private reports.

Revision ID: 0001_private_reports
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_private_reports"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stored_reports",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("access_token_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("image_facts", sa.JSON(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_stored_reports_access_token_hash", "stored_reports", ["access_token_hash"], unique=False)
    op.create_index("ix_stored_reports_expires_at", "stored_reports", ["expires_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_stored_reports_expires_at", table_name="stored_reports")
    op.drop_index("ix_stored_reports_access_token_hash", table_name="stored_reports")
    op.drop_table("stored_reports")

"""Create metadata-only audio/video reports.

Revision ID: 0002_media_reports
Revises: 0001_private_reports
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_media_reports"
down_revision = "0001_private_reports"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stored_media_reports",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("access_token_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("media_type", sa.String(length=8), nullable=False),
        sa.Column("media_facts", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_stored_media_reports_access_token_hash", "stored_media_reports", ["access_token_hash"], unique=False)
    op.create_index("ix_stored_media_reports_expires_at", "stored_media_reports", ["expires_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_stored_media_reports_expires_at", table_name="stored_media_reports")
    op.drop_index("ix_stored_media_reports_access_token_hash", table_name="stored_media_reports")
    op.drop_table("stored_media_reports")

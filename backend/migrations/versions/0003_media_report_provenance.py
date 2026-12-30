"""Add optional C2PA provenance summary to media reports.

Revision ID: 0003_media_report_provenance
Revises: 0002_media_reports
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_media_report_provenance"
down_revision = "0002_media_reports"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "stored_media_reports",
        sa.Column("provenance", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("stored_media_reports", "provenance")

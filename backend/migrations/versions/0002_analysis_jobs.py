"""Persist encrypted analysis jobs.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "analysis_jobs",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("resume_id", sa.String(32), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("expires_at", sa.Float(), nullable=False),
        sa.Column("payload", sa.LargeBinary(), nullable=False),
    )
    op.create_index("ix_analysis_jobs_resume_id", "analysis_jobs", ["resume_id"])
    op.create_index("ix_analysis_jobs_expires_at", "analysis_jobs", ["expires_at"])


def downgrade() -> None:
    op.drop_table("analysis_jobs")

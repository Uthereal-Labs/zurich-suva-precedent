"""source of assessments and triage checks: the pipeline or a job

Revision ID: 5c1f0e9a7b23
Revises: 833765fb31be
Create Date: 2026-11-28 10:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "5c1f0e9a7b23"
down_revision = "833765fb31be"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assessments", sa.Column("source", sa.String(), server_default="pipeline", nullable=False))
    op.add_column("triage_checks", sa.Column("source", sa.String(), server_default="pipeline", nullable=False))


def downgrade() -> None:
    op.drop_column("triage_checks", "source")
    op.drop_column("assessments", "source")

"""remove "add a ruling": its events, its assess jobs and their results, and the source columns

Revision ID: 9e3b5d7f2a41
Revises: 7d2a4b8e1c90
Create Date: 2026-11-28 01:10:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "9e3b5d7f2a41"
down_revision = "7d2a4b8e1c90"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM events WHERE kind = 'add'")
    op.execute("DELETE FROM jobs WHERE kind = 'assess'")
    op.execute("DELETE FROM assessments WHERE source = 'job'")
    op.execute("DELETE FROM triage_checks WHERE source = 'job'")
    op.drop_column("triage_checks", "source")
    op.drop_column("assessments", "source")


def downgrade() -> None:
    op.add_column("assessments", sa.Column("source", sa.String(), server_default="pipeline", nullable=False))
    op.add_column("triage_checks", sa.Column("source", sa.String(), server_default="pipeline", nullable=False))

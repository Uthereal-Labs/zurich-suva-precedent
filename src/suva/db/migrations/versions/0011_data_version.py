"""add data_version: the version of the pipeline data, for the row cache of the API

Revision ID: 3f6b9d2a7c41
Revises: 85e3cfe7d729
Create Date: 2026-11-28 11:20:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "3f6b9d2a7c41"
down_revision = "85e3cfe7d729"
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = op.create_table(
        "data_version",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.bulk_insert(table, [{"id": 1, "version": "initial"}])


def downgrade() -> None:
    op.drop_table("data_version")

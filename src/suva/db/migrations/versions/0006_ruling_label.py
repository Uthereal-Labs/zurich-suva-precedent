"""Suva's label of each ruling, for the measures of the relevance rules

Revision ID: 7d2a4b8e1c90
Revises: 5c1f0e9a7b23
Create Date: 2026-11-28 11:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "7d2a4b8e1c90"
down_revision = "5c1f0e9a7b23"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("rulings", sa.Column("label", sa.String(), server_default="unknown", nullable=False))


def downgrade() -> None:
    op.drop_column("rulings", "label")

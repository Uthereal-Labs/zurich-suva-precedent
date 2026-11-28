"""add gists

Revision ID: 833765fb31be
Revises: 48ed74f9e891
Create Date: 2026-11-28 00:35:49.850981
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "833765fb31be"
down_revision = "48ed74f9e891"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "gists",
        sa.Column("case", sa.String(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("blocked", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["case"],
            ["rulings.case"],
        ),
        sa.PrimaryKeyConstraint("case"),
    )


def downgrade() -> None:
    op.drop_table("gists")

"""add whys: the legal reason for the grade of a ruling (suva.why)

Revision ID: 85e3cfe7d729
Revises: 5c8e2f7a9d13
Create Date: 2026-11-28 10:27:46.921140
"""

import sqlalchemy as sa
from alembic import op

revision = "85e3cfe7d729"
down_revision = "5c8e2f7a9d13"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "whys",
        sa.Column("case", sa.String(), nullable=False),
        sa.Column("why_de", sa.Text(), nullable=False),
        sa.Column("why_fr", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["case"], ["rulings.case"]),
        sa.PrimaryKeyConstraint("case"),
    )


def downgrade() -> None:
    op.drop_table("whys")

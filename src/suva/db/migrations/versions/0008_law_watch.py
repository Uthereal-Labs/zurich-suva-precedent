"""add law watch: Fedlex versions and changes, business of the Federal Assembly, refreshes

Revision ID: ed14183c4f90
Revises: 9e3b5d7f2a41
Create Date: 2026-11-28 00:54:05.488975
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "ed14183c4f90"
down_revision = "9e3b5d7f2a41"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "law_changes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("act", sa.String(), nullable=False),
        sa.Column("version", sa.Date(), nullable=False),
        sa.Column("article", sa.String(), nullable=False),
        sa.Column("paragraph", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("de_before", sa.Text(), nullable=False),
        sa.Column("de_after", sa.Text(), nullable=False),
        sa.Column("fr_before", sa.Text(), nullable=False),
        sa.Column("fr_after", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("law_changes_version", "law_changes", ["act", "version"], unique=False)
    op.create_table(
        "law_checks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("queries", sa.Integer(), nullable=False),
        sa.Column("downloads", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "law_versions",
        sa.Column("act", sa.String(), nullable=False),
        sa.Column("version", sa.Date(), nullable=False),
        sa.Column("title_de", sa.Text(), nullable=False),
        sa.Column("title_fr", sa.Text(), nullable=False),
        sa.Column("articles", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("act", "version"),
    )
    op.create_table(
        "parliament_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("number", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("title_de", sa.Text(), nullable=False),
        sa.Column("title_fr", sa.Text(), nullable=False),
        sa.Column("status_de", sa.Text(), nullable=False),
        sa.Column("status_fr", sa.Text(), nullable=False),
        sa.Column("submitted", sa.Date(), nullable=False),
        sa.Column("acts", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("parliament_items")
    op.drop_table("law_versions")
    op.drop_table("law_checks")
    op.drop_index("law_changes_version", table_name="law_changes")
    op.drop_table("law_changes")

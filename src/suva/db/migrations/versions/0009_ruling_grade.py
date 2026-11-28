"""grade 1 to 4 replaces the verdict: the near signal of each ruling, grade events, filters of the assistant links

Revision ID: 5c8e2f7a9d13
Revises: ed14183c4f90
Create Date: 2026-11-28 10:30:00.000000
"""

import json

import sqlalchemy as sa
from alembic import op

from suva.gist import near

revision = "5c8e2f7a9d13"
down_revision = "ed14183c4f90"
branch_labels = None
depends_on = None

LINK_FILTERS = {"shortlisted": "relevant", "review": "look", "excluded": "all", "": ""}
LINK_STATUSES = {"relevant": "shortlisted", "look": "review", "all": "excluded", "": ""}


def upgrade() -> None:
    op.add_column("rulings", sa.Column("near", sa.Boolean(), server_default=sa.false(), nullable=False))
    connection = op.get_bind()
    rulings = connection.execute(sa.text('SELECT "case", area, laws_cited, text FROM rulings')).mappings()
    cases = [ruling["case"] for ruling in rulings if near(dict(ruling))]
    if cases:
        connection.execute(sa.text('UPDATE rulings SET near = true WHERE "case" = ANY(:cases)'), {"cases": cases})
    op.execute(
        "UPDATE events SET kind = 'grade', payload = jsonb_build_object("
        "'grade', CASE payload->>'verdict' WHEN 'relevant' THEN 4 WHEN 'not_relevant' THEN 1 END, "
        "'note', payload->'note') WHERE kind = 'verdict'"
    )
    rename_link_field(connection, "status", "filter", LINK_FILTERS)


def downgrade() -> None:
    rename_link_field(op.get_bind(), "filter", "status", LINK_STATUSES)
    op.execute(
        "UPDATE events SET kind = 'verdict', payload = jsonb_build_object("
        "'verdict', CASE WHEN (payload->>'grade')::int >= 3 THEN 'relevant' "
        "WHEN (payload->>'grade')::int <= 2 THEN 'not_relevant' END, "
        "'note', payload->'note') WHERE kind = 'grade'"
    )
    op.drop_column("rulings", "near")


def rename_link_field(connection: sa.Connection, old: str, new: str, values: dict[str, str]) -> None:
    """Rename the field of each link in the stored answers of the assistant, with its value."""
    turns = connection.execute(
        sa.text("SELECT id, output FROM assistant_turns WHERE jsonb_typeof(output) = 'object'")
    ).all()
    for turn_id, output in turns:
        output["links"] = [
            {key: value for key, value in link.items() if key != old} | {new: values.get(link.get(old, ""), "")}
            for link in output.get("links") or []
        ]
        connection.execute(
            sa.text("UPDATE assistant_turns SET output = CAST(:output AS jsonb) WHERE id = :id"),
            {"output": json.dumps(output), "id": turn_id},
        )

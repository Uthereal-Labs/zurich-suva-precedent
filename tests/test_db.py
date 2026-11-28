import json
from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, MetaData, Table, insert, select, text, update
from sqlalchemy.orm import Session

from suva.db import alembic_config
from suva.db.load import load, ruling_row
from suva.db.schema import Base, Summary

RULING = {
    "case": "8C_1/2026",
    "quarter": "2026 Q2",
    "label": "target",
    "decided": "2026-04-10",
    "published": "",
    "language": "de",
    "chamber_name": "IV",
    "area": "Unfallversicherung",
    "subject": "Unfall",
    "lower_court": "",
    "parties": "",
    "judges": "",
    "outcome": "dismissed",
    "operative_part": "",
    "suva_party": False,
    "laws_cited": {},
    "precedents_cited": [],
    "bger_url": "",
    "text": "",
}


def test_the_migrations_match_the_schema(db: Engine) -> None:
    """suva.db.schema changes only with a migration (make db-revision)."""
    with db.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []


def test_loading_twice_keeps_the_results_of_jobs(tmp_path: Path, db: Engine) -> None:
    summary = {"case": "8C_1/2026", "text_de": "Pipeline", "text_fr": "Pipeline"}
    for name, row in (("rulings/rulings.jsonl", RULING), ("summaries/2026-Q2.jsonl", summary)):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(json.dumps(row) + "\n", encoding="utf-8")
    (tmp_path / "shortlist").mkdir()
    (tmp_path / "shortlist/2026-Q2.jsonl").write_text("", encoding="utf-8")
    load(tmp_path, db)
    with Session(db) as session, session.begin():
        session.execute(update(Summary).values(text_de="Job", source="job"))
    assert load(tmp_path, db)["rulings"] == 1
    with Session(db) as session:
        assert session.scalar(select(Summary.text_de)) == "Job"


EVENTS = """INSERT INTO events ("case", at, kind, payload, undone) VALUES
('8C_1/2026', now(), 'verdict', '{"verdict": "relevant", "note": "BGE"}', false),
('6B_2/2026', now(), 'verdict', '{"verdict": "not_relevant", "note": null}', false),
('8C_1/2026', now(), 'verdict', '{"verdict": null}', false)"""
TURN = """INSERT INTO assistant_turns (conversation, question, language, quarter, status, created_at, output, steps,
transcript) VALUES ('c', 'q', 'de', '2026-Q2', 'done', now(), CAST(:output AS jsonb), '[]', '[]')"""


def test_the_grade_migration_converts_the_verdicts_and_sets_the_near_signal(db: Engine) -> None:
    """Verdict relevant becomes grade 4, not relevant grade 1; the links of the assistant name a list filter."""
    config = alembic_config(db.url.render_as_string(hide_password=False))
    command.downgrade(config, "ed14183c4f90")
    near = ruling_row(RULING | {"text": "Der Unfall."})
    far = ruling_row(RULING | {"case": "6B_2/2026", "area": "Strafrecht", "text": "Ein Diebstahl."})
    links = [
        {"label": "Liste", "ruling": "", "status": "review"},
        {"label": "Urteil", "ruling": "8C_1-2026", "status": ""},
    ]
    with db.begin() as connection:
        rulings = Table("rulings", MetaData(), autoload_with=connection)
        connection.execute(insert(rulings), [{k: v for k, v in r.items() if k != "near"} for r in (near, far)])
        connection.execute(text(EVENTS))
        connection.execute(text(TURN), {"output": json.dumps({"answer": "…", "citations": [], "links": links})})
    command.upgrade(config, "head")
    with db.connect() as connection:
        events = connection.execute(text("SELECT kind, payload FROM events ORDER BY id")).all()
        signals = dict(connection.execute(text('SELECT "case", near FROM rulings')).all())
        output = connection.execute(text("SELECT output FROM assistant_turns")).scalar_one()
    assert [tuple(event) for event in events] == [
        ("grade", {"grade": 4, "note": "BGE"}),
        ("grade", {"grade": 1, "note": None}),
        ("grade", {"grade": None, "note": None}),
    ]
    assert signals == {"8C_1/2026": True, "6B_2/2026": False}
    assert [link["filter"] for link in output["links"]] == ["look", ""]

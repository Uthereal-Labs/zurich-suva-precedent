"""Load the pipeline files into the database: rulings, Knowledge objects, assessments, triage and movement checks,
summaries, gists, the Whys of the grades, the submitted order and the bger.ch daily lists. Every write is an upsert,
so a second run updates in place.

DETAILS >>>
A quarter is loaded when it has a shortlist (data/shortlist/<quarter>.jsonl). Results that a job wrote for one ruling
(source "job") are kept: the pipeline files do not overwrite them.

Usage: python -m suva.db.load data   (make db-load)
"""

import argparse
import json
from collections.abc import Iterable, Iterator
from datetime import date
from itertools import batched
from pathlib import Path
from typing import Final
from uuid import uuid4

from sqlalchemy import Connection, Engine, inspect
from sqlalchemy.dialects.postgresql import insert

from suva.candidates import is_candidate
from suva.caselaw import wording_signals
from suva.db import engine
from suva.db.schema import (
    Assessment,
    Base,
    DataVersion,
    Extraction,
    Gist,
    MovementCheck,
    Publication,
    Ruling,
    Submission,
    Summary,
    TriageCheck,
    Why,
)
from suva.dossier import SIMPLIFIED_RE
from suva.gist import near
from suva.knowledge.source import split_ruling
from suva.publications import load_publications
from suva.trends import evidence_of, topic_of

BATCH: Final = 500


def rows(path: Path) -> Iterator[dict]:
    if path.exists():
        with path.open(encoding="utf-8") as lines:
            yield from map(json.loads, lines)


def ruling_row(ruling: dict) -> dict:
    weighed, rejected = evidence_of(ruling["text"])
    signals = wording_signals(split_ruling(ruling["text"])) if is_candidate(ruling) else []
    return {
        "case": ruling["case"],
        "quarter": ruling["quarter"],
        "label": ruling["label"],
        "decided": date.fromisoformat(ruling["decided"]),
        "published": ruling["published"] or None,
        "language": ruling["language"],
        "chamber_name": ruling["chamber_name"],
        "area": ruling["area"],
        "subject": ruling["subject"],
        "lower_court": ruling["lower_court"],
        "parties": ruling["parties"],
        "judges": ruling["judges"],
        "outcome": ruling["outcome"],
        "operative_part": ruling["operative_part"],
        "suva_party": bool(ruling["suva_party"]),
        "laws_cited": ruling["laws_cited"],
        "precedents_cited": ruling["precedents_cited"],
        "bger_url": ruling["bger_url"],
        "simplified": bool(SIMPLIFIED_RE.search(ruling["text"][:3000])),
        "text": ruling["text"],
        "topic": topic_of(ruling),
        "evidence_weighed": weighed,
        "evidence_rejected": rejected,
        "signals": [signal.model_dump() for signal in signals],
        "near": near(ruling),
    }


def extraction_row(extraction: dict, source: str = "pipeline") -> dict:
    claims = extraction["claims"]
    return {
        "case": extraction["case"],
        "payload": extraction,
        "novelty": extraction["contribution"]["novelty"],
        "changed": any(c["rule"] and c["rule"]["status"] == "changed" for c in claims),
        "source": source,
    }


def upsert(db: Engine, table: type[Base], values: Iterable[dict], keep_jobs: bool = False) -> int:
    """Insert or update the rows by primary key; with `keep_jobs`, a row that a job wrote stays. Each call writes a new
    data version."""
    count = 0
    with db.begin() as connection:
        for batch in batched(values, BATCH):
            statement = insert(table).values(list(batch))
            mapper = inspect(table)
            keys = [c.name for c in mapper.primary_key]
            update = {c.name: statement.excluded[c.name] for c in mapper.columns if c.name not in keys}
            where = mapper.columns["source"] != "job" if keep_jobs else None
            connection.execute(statement.on_conflict_do_update(index_elements=keys, set_=update, where=where))
            count += len(batch)
        write_version(connection)
    return count


def write_version(connection: Connection) -> None:
    """Write a new data version: the API builds its cached rows again (suva.api.repository.cached_rows)."""
    version = insert(DataVersion).values(id=1, version=uuid4().hex)
    connection.execute(version.on_conflict_do_update(index_elements=["id"], set_={"version": version.excluded.version}))


def load(data: Path, db: Engine) -> dict[str, int]:
    counts = {"rulings": upsert(db, Ruling, map(ruling_row, rows(data / "rulings" / "rulings.jsonl")))}
    extractions = map(extraction_row, rows(data / "knowledge" / "extractions.jsonl"))
    counts["extractions"] = upsert(db, Extraction, extractions, keep_jobs=True)
    publications = load_publications(data / "bger").values()
    counts["publications"] = upsert(
        db, Publication, ({"case": p.case, "decided": p.decided, "published": p.published} for p in publications)
    )
    for path in sorted((data / "shortlist").glob("????-Q?.jsonl")):
        quarter_id = path.stem
        quarter = quarter_id.replace("-", " ")
        assessments = [{"case": r["case"], "quarter": quarter, "score": r["score"], "payload": r} for r in rows(path)]
        counts[f"assessments {quarter_id}"] = upsert(db, Assessment, assessments)
        triage = rows(data / "triage" / f"{quarter_id}-decisions.jsonl")
        counts[f"triage {quarter_id}"] = upsert(
            db, TriageCheck, ({"case": r.pop("case"), "payload": r} for r in triage)
        )
        movement = rows(data / "graph" / f"movement-{quarter_id}.jsonl")
        counts[f"movement {quarter_id}"] = upsert(
            db,
            MovementCheck,
            (
                {
                    "case": r["case"],
                    "holdings": r["holdings"],
                    "departs": any(h["verdict"] == "departs" for h in r["holdings"]),
                }
                for r in movement
            ),
        )
        summaries = rows(data / "summaries" / f"{quarter_id}.jsonl")
        counts[f"summaries {quarter_id}"] = upsert(
            db,
            Summary,
            (
                {"case": r["case"], "text_de": r["text_de"], "text_fr": r["text_fr"], "source": "pipeline"}
                for r in summaries
            ),
            keep_jobs=True,
        )
        gists = rows(data / "gists" / f"{quarter_id}.jsonl")
        counts[f"gists {quarter_id}"] = upsert(
            db,
            Gist,
            (
                {"case": r.pop("case"), "blocked": "blocked" in r, "payload": None if "blocked" in r else r}
                for r in gists
            ),
        )
        whys = rows(data / "whys" / f"{quarter_id}.jsonl")
        counts[f"whys {quarter_id}"] = upsert(
            db, Why, ({"case": r["case"], "why_de": r["why_de"], "why_fr": r["why_fr"]} for r in whys)
        )
        submission = data / "shortlist" / f"{quarter_id}.txt"
        if submission.exists():
            listed = submission.read_text(encoding="utf-8").strip().split(", ")
            ranks = [{"case": case, "quarter": quarter, "rank": rank} for rank, case in enumerate(listed, 1)]
            counts[f"submission {quarter_id}"] = upsert(db, Submission, ranks)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("data", type=Path)
    args = parser.parse_args()
    for name, count in load(args.data, engine()).items():
        print(f"{name}: {count}")


if __name__ == "__main__":
    main()

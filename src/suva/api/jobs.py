"""Work of the pipeline on one ruling, on an expert's request: a job in Postgres, run in a background thread.

`summarise` writes the summaries of a ruling.

DETAILS >>>
One worker thread runs the jobs in order, so the app never runs two model passes at once. A job lives in the API
process: when the API starts, a job that was queued or running is marked failed (the process that ran it is gone).
Results go into the pipeline tables with source "job", and `make db-load` keeps them.
"""

import asyncio
import logging
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Final

from sqlalchemy import Engine, inspect, select, update
from sqlalchemy.orm import Session

from suva.api.models import JobKind, JobOutput
from suva.db import schema
from suva.db.load import extraction_row, upsert
from suva.knowledge.extract import extraction_rows
from suva.summary import EXAMPLES, write_summaries
from suva.terminology.base import TermBase

EXECUTOR: Final = ThreadPoolExecutor(max_workers=1, thread_name_prefix="job")
UNFINISHED: Final = ("queued", "running")
logger = logging.getLogger(__name__)


def prepare(engine: Engine, case: str, examples: Iterable[str]) -> tuple[dict[str, dict], dict[str, dict]]:
    """The rulings and Knowledge objects of the case and of the examples of a step, in the shape of the pipeline
    files. When the case has no Knowledge objects, extract them and write them first."""
    cases = [case, *examples]
    with Session(engine) as session:
        rulings = {
            r.case: {c.key: getattr(r, c.key) for c in inspect(schema.Ruling).columns} | {"decided": str(r.decided)}
            for r in session.scalars(select(schema.Ruling).where(schema.Ruling.case.in_(cases)))
        }
        extractions = {
            e.case: e.payload
            for e in session.scalars(select(schema.Extraction).where(schema.Extraction.case.in_(cases)))
        }
    if case not in extractions:
        [extractions[case]] = asyncio.run(extraction_rows([rulings[case]], concurrency=8))
        upsert(engine, schema.Extraction, [extraction_row(extractions[case], source="job")])
    return rulings, extractions


def summarise(engine: Engine, case: str) -> None:
    """Write the Knowledge objects of the ruling (when it has none) and its German and French summaries."""
    rulings, extractions = prepare(engine, case, EXAMPLES)
    [summary] = asyncio.run(write_summaries([case], rulings, extractions, TermBase.from_env(), concurrency=1))
    upsert(
        engine,
        schema.Summary,
        [{"case": case, "text_de": summary.text_de, "text_fr": summary.text_fr, "source": "job"}],
    )


RUNNERS: Final[dict[JobKind, Callable[[Engine, str], None]]] = {"summarise": summarise}


@dataclass(frozen=True)
class Jobs:
    engine: Engine
    runners: dict[JobKind, Callable[[Engine, str], None]] = field(default_factory=lambda: RUNNERS)

    def start(self, case: str, kind: JobKind) -> JobOutput:
        """Queue a job; when the same job is already queued or running, return that one."""
        with Session(self.engine) as session, session.begin():
            job = session.scalar(
                select(schema.Job).where(
                    schema.Job.case == case, schema.Job.kind == kind, schema.Job.status.in_(UNFINISHED)
                )
            )
            if job is None:
                job = schema.Job(case=case, kind=kind, status="queued", created_at=datetime.now(UTC))
                session.add(job)
                session.flush()
                EXECUTOR.submit(self.run, job.id, case, kind)
            return self.output(job)

    def run(self, job_id: int, case: str, kind: JobKind) -> None:
        self.finish(job_id, "running")
        try:
            self.runners[kind](self.engine, case)
        except Exception as error:
            logger.exception("Job %s (%s %s) failed", job_id, kind, case)
            self.finish(job_id, "failed", str(error) or type(error).__name__)
        else:
            self.finish(job_id, "done")

    def finish(self, job_id: int, status: str, error: str | None = None) -> None:
        finished = datetime.now(UTC) if status in ("done", "failed") else None
        with Session(self.engine) as session, session.begin():
            session.execute(
                update(schema.Job)
                .where(schema.Job.id == job_id)
                .values(status=status, finished_at=finished, error=error)
            )

    def get(self, job_id: int) -> JobOutput | None:
        with Session(self.engine) as session:
            job = session.get(schema.Job, job_id)
            return self.output(job) if job else None

    def of_case(self, case: str) -> list[JobOutput]:
        """The jobs of a ruling, newest first."""
        with Session(self.engine) as session:
            jobs = session.scalars(select(schema.Job).where(schema.Job.case == case).order_by(schema.Job.id.desc()))
            return [self.output(job) for job in jobs]

    def fail_unfinished(self) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(
                update(schema.Job)
                .where(schema.Job.status.in_(UNFINISHED))
                .values(status="failed", finished_at=datetime.now(UTC), error="The API stopped before the job ended.")
            )

    @staticmethod
    def output(job: schema.Job) -> JobOutput:
        return JobOutput.model_validate(
            {
                "id": job.id,
                "case": job.case,
                "kind": job.kind,
                "status": job.status,
                "created_at": job.created_at.astimezone(UTC).isoformat(timespec="seconds"),
                "finished_at": job.finished_at.astimezone(UTC).isoformat(timespec="seconds")
                if job.finished_at
                else None,
                "error": job.error,
            }
        )

"""Turns of the app assistant: a question, run by the harness of suva.assistant in a background thread, with every
tool call recorded while it runs.

DETAILS >>>
Each turn has a folder data/llm/assistant/<id>: `trace.jsonl` (one line per tool call, written by
suva.assistant.server while the turn runs) and `run/` (the FX home with the session). The steps, the answer and the
FX session (the model's messages, for debugging) go into the database when the turn ends. With the Langfuse settings
of suva.agent, the ended turn is also one Langfuse trace: the conversation is the session, each tool call a tool span
with its real timing, and the FX session a span with the model's messages. When the API starts, a turn that was
running is marked failed. Answers are never cached: the data of the app changes.
"""

import asyncio
import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from opentelemetry import trace
from sqlalchemy import Engine, select, update
from sqlalchemy.orm import Session

from suva.agent import DATA, tracer_provider
from suva.api.models import AnswerOutput, StepOutput, TranscriptEntry, TurnInput, TurnOutput
from suva.assistant.harness import HARNESS, AssistantInput, AssistantOutput, Turn, language_of
from suva.db import schema
from suva.harness import Harness

EXECUTOR: Final = ThreadPoolExecutor(max_workers=4, thread_name_prefix="assistant")
FOLDER: Final = DATA / "assistant"
MAX_TEXT: Final = 20_000
logger = logging.getLogger(__name__)


def folder(turn_id: int) -> Path:
    return FOLDER / str(turn_id)


def read_steps(turn_id: int) -> list[StepOutput]:
    """The tool calls of a turn so far, from its trace file."""
    path = folder(turn_id) / "trace.jsonl"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [StepOutput.model_validate_json(line) for line in lines if line.strip()]


def read_transcript(turn_id: int) -> list[TranscriptEntry]:
    """The FX session of a turn: the input, each tool call and result, and each message of the model."""
    entries = []
    for events in sorted((folder(turn_id) / "run" / ".fx" / "sessions").glob("*/events.jsonl")):
        for line in events.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            [(kind, event)] = record["event"].items()
            at = record["timestamp_ms"]
            if kind in ("user", "assistant"):
                entries.append(TranscriptEntry(at_ms=at, kind=kind, tool=None, text=event["text"][:MAX_TEXT]))
            elif kind == "tool_call":
                text = event["arguments_json"][:MAX_TEXT]
                entries.append(TranscriptEntry(at_ms=at, kind=kind, tool=event["tool_name"], text=text))
            elif kind == "tool_result":
                result = events.parent / "tool-results" / event["artifact_ref"]
                text = result.read_text(encoding="utf-8")[:MAX_TEXT] if result.exists() else event["status"]
                entries.append(TranscriptEntry(at_ms=at, kind=kind, tool=event["tool_name"], text=text))
    return entries


@dataclass(frozen=True)
class Turns:
    engine: Engine
    harness: Harness[AssistantInput, AssistantOutput] = field(default=HARNESS)

    def start(self, turn: TurnInput) -> TurnOutput:
        with Session(self.engine) as session, session.begin():
            history = session.scalars(
                select(schema.AssistantTurn)
                .where(schema.AssistantTurn.conversation == turn.conversation, schema.AssistantTurn.status == "done")
                .order_by(schema.AssistantTurn.id)
            ).all()
            row = schema.AssistantTurn(
                conversation=turn.conversation,
                question=turn.question,
                language=turn.language,
                quarter=turn.quarter,
                status="running",
                created_at=datetime.now(UTC),
            )
            session.add(row)
            session.flush()
            given = AssistantInput(
                question=turn.question,
                language=language_of(turn.question) or turn.language,
                today=datetime.now(UTC).date().isoformat(),
                quarter=turn.quarter,
                history=[Turn(question=t.question, answer=(t.output or {}).get("answer", "")) for t in history],
            )
            EXECUTOR.submit(self.run, row.id, given)
            return self.output(row)

    def run(self, turn_id: int, given: AssistantInput) -> None:
        here = folder(turn_id)
        here.mkdir(parents=True, exist_ok=True)
        output: AssistantOutput | None = None
        error = None
        try:
            settings = {"SUVA_ASSISTANT_TRACE": str((here / "trace.jsonl").resolve())}
            output = asyncio.run(self.harness.run_once(given, here / "run", settings))
        except Exception as failure:
            logger.exception("Assistant turn %s failed", turn_id)
            error = str(failure) or type(failure).__name__
        values = {
            "status": "failed" if output is None else "done",
            "finished_at": datetime.now(UTC),
            "output": output.model_dump(mode="json") if output else None,
            "steps": [step.model_dump(mode="json") for step in read_steps(turn_id)],
            "transcript": [entry.model_dump(mode="json") for entry in read_transcript(turn_id)],
            "error": error,
        }
        with Session(self.engine) as session, session.begin():
            row = session.get_one(schema.AssistantTurn, turn_id)
            started, conversation = row.created_at, row.conversation
            session.execute(update(schema.AssistantTurn).where(schema.AssistantTurn.id == turn_id).values(**values))
        trace_turn(turn_id, conversation, started, given, values)

    def get(self, turn_id: int) -> TurnOutput | None:
        with Session(self.engine) as session:
            row = session.get(schema.AssistantTurn, turn_id)
            return self.output(row) if row else None

    def transcript(self, turn_id: int) -> list[TranscriptEntry] | None:
        with Session(self.engine) as session:
            row = session.get(schema.AssistantTurn, turn_id)
            return [TranscriptEntry.model_validate(entry) for entry in row.transcript] if row else None

    def fail_unfinished(self) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(
                update(schema.AssistantTurn)
                .where(schema.AssistantTurn.status == "running")
                .values(status="failed", finished_at=datetime.now(UTC), error="The API stopped before the turn ended.")
            )

    @staticmethod
    def output(row: schema.AssistantTurn) -> TurnOutput:
        """A running turn reads its steps from the trace file; an ended one from the database."""
        steps = read_steps(row.id) if row.status == "running" else [StepOutput.model_validate(s) for s in row.steps]
        return TurnOutput.model_validate(
            {
                "id": row.id,
                "conversation": row.conversation,
                "question": row.question,
                "status": row.status,
                "created_at": row.created_at.astimezone(UTC).isoformat(timespec="seconds"),
                "finished_at": row.finished_at.astimezone(UTC).isoformat(timespec="seconds")
                if row.finished_at
                else None,
                "steps": steps,
                "answer": AnswerOutput.model_validate(row.output) if row.output else None,
                "error": row.error,
            }
        )


def trace_turn(turn_id: int, conversation: str, started: datetime, given: AssistantInput, values: dict) -> None:
    """Send an ended turn to Langfuse (see the module docstring); without the settings, nothing happens."""
    if (provider := tracer_provider()) is None:
        return
    tracer = provider.get_tracer("suva.assistant")
    finished: datetime = values["finished_at"]
    root = tracer.start_span(
        HARNESS.name,
        start_time=int(started.timestamp() * 1e9),
        attributes={
            "langfuse.trace.name": HARNESS.name,
            "langfuse.session.id": conversation,
            "langfuse.trace.tags": [HARNESS.name, values["status"]],
            "langfuse.trace.metadata.turn": turn_id,
            "langfuse.trace.input": given.model_dump_json(),
            "langfuse.trace.output": json.dumps(values["output"] or {"error": values["error"]}, ensure_ascii=False),
            "langfuse.observation.input": given.model_dump_json(),
            "langfuse.observation.output": json.dumps(
                values["output"] or {"error": values["error"]}, ensure_ascii=False
            ),
            "langfuse.observation.level": "DEFAULT" if values["status"] == "done" else "ERROR",
        },
    )
    context = trace.set_span_in_context(root)
    for step in values["steps"]:
        span = tracer.start_span(
            step["tool"],
            context=context,
            start_time=step["start_ms"] * 1_000_000,
            attributes={
                "langfuse.observation.type": "tool",
                "langfuse.observation.input": json.dumps(step["arguments"], ensure_ascii=False),
                "langfuse.observation.output": step["result"],
                "langfuse.observation.level": "DEFAULT" if step["status"] == "done" else "ERROR",
            },
        )
        span.end(end_time=step["end_ms"] * 1_000_000)
    session = tracer.start_span(
        "fx-session",
        context=context,
        start_time=int(started.timestamp() * 1e9),
        attributes={
            "langfuse.observation.type": "generation",
            "gen_ai.request.model": os.environ.get("LLM_NAME", ""),
            "langfuse.observation.input": json.dumps(
                [e for e in values["transcript"] if e["kind"] == "user"], ensure_ascii=False
            ),
            "langfuse.observation.output": json.dumps(
                [e for e in values["transcript"] if e["kind"] != "user"], ensure_ascii=False
            ),
        },
    )
    session.end(end_time=int(finished.timestamp() * 1e9))
    root.end(end_time=int(finished.timestamp() * 1e9))
    provider.force_flush()

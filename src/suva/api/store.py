"""The decisions of the experts: an event log in Postgres, folded into the current decision of each ruling.

DETAILS >>>
Every change is one event (grade, edit, approval, request, action), never an update in place, so the history of a
ruling is the log itself. A highlight or a comment on the original ruling is an event of the kind "annotate": it is
not a decision, so the decisions, their history and a reset do not include it. The rules of the grade that the experts save are one row (schema.RuleSettings); a save
writes a new data version, so the cached rows of the API take the new grades. Undo marks an event as undone; the fold skips it. A reset is an event without a ruling: the
fold ignores everything before the newest reset that is not undone, so "undo reset" brings every decision back.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

from pydantic import BaseModel
from sqlalchemy import Engine, delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from suva.api.models import AnnotationInput, AnnotationOutput, DecisionOutput, EventInput, EventOutput, RulesInput
from suva.db import schema
from suva.db.load import write_version

ANNOTATE: Final = "annotate"


def iso(at: datetime) -> str:
    return at.astimezone(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True)
class Store:
    engine: Engine

    def annotate(self, case: str, annotation: AnnotationInput) -> None:
        row = schema.Event(case=case, at=datetime.now(UTC), kind=ANNOTATE, payload=annotation.model_dump())
        with Session(self.engine) as session, session.begin():
            session.add(row)

    def annotations(self, case: str) -> list[AnnotationOutput]:
        """The active highlights and comments of a ruling, oldest first."""
        query = select(schema.Event).where(
            schema.Event.case == case, schema.Event.kind == ANNOTATE, ~schema.Event.undone
        )
        with Session(self.engine) as session:
            rows = session.scalars(query.order_by(schema.Event.id)).all()
        return [AnnotationOutput.model_validate({"id": row.id, "at": iso(row.at)} | row.payload) for row in rows]

    def record(self, case: str | None, event: EventInput | None = None) -> int:
        """Append an event; `event=None` with `case=None` is a reset of all decisions."""
        payload = event.model_dump(exclude={"kind"}) if isinstance(event, BaseModel) else {}
        row = schema.Event(case=case, at=datetime.now(UTC), kind=event.kind if event else "reset", payload=payload)
        with Session(self.engine) as session, session.begin():
            session.add(row)
            session.flush()
            return row.id

    def save_rules(self, rules: RulesInput) -> None:
        values = rules.model_dump() | {"id": 1, "saved": datetime.now(UTC)}
        statement = insert(schema.RuleSettings).values(values)
        with self.engine.begin() as connection:
            update_ = {key: statement.excluded[key] for key in values if key != "id"}
            connection.execute(statement.on_conflict_do_update(index_elements=["id"], set_=update_))
            write_version(connection)

    def reset_rules(self) -> None:
        """Go back to the rules of the pipeline."""
        with self.engine.begin() as connection:
            connection.execute(delete(schema.RuleSettings))
            write_version(connection)

    def undo(self, event_id: int, annotation: bool = False) -> bool:
        """Undo a decision, or with `annotation` delete a highlight or comment."""
        kind = schema.Event.kind == ANNOTATE if annotation else schema.Event.kind != ANNOTATE
        statement = (
            update(schema.Event)
            .where(schema.Event.id == event_id, ~schema.Event.undone, kind)
            .values(undone=True)
            .returning(schema.Event.id)
        )
        with Session(self.engine) as session, session.begin():
            return session.scalar(statement) is not None

    def events(self) -> dict[str, list[EventOutput]]:
        """The active events of each ruling, oldest first: not undone and after the newest active reset."""
        with Session(self.engine) as session:
            active = select(schema.Event).where(~schema.Event.undone, schema.Event.kind != ANNOTATE)
            rows = session.scalars(active.order_by(schema.Event.id)).all()
        resets = [row.id for row in rows if row.kind == "reset"]
        since = resets[-1] if resets else 0
        by_case: dict[str, list[EventOutput]] = {}
        for row in rows:
            if row.id > since and row.case:
                event = EventOutput.model_validate({"id": row.id, "at": iso(row.at), "kind": row.kind} | row.payload)
                by_case.setdefault(row.case, []).append(event)
        return by_case

    @staticmethod
    def fold(case: str, ruling_id: str, history: list[EventOutput]) -> DecisionOutput:
        """The current decision of a ruling from its events."""
        decision = DecisionOutput(
            case=case,
            id=ruling_id,
            grade=None,
            note=None,
            text_de=None,
            text_fr=None,
            approved_at=None,
            summary_requested_at=None,
            actions=[],
            history=history,
        )
        for event in history:
            if event.kind == "grade":
                decision.grade, decision.note = event.grade, event.note if event.grade else None
            elif event.kind == "edit" and event.language == "de":
                decision.text_de = event.text
            elif event.kind == "edit":
                decision.text_fr = event.text
            elif event.kind in ("approve", "unapprove"):
                decision.approved_at = event.at if event.kind == "approve" else None
            elif event.kind == "request_summary":
                decision.summary_requested_at = event.at
            elif event.kind == "action" and event.action:
                decision.actions.append(event.action)
        return decision

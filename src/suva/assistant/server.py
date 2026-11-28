"""MCP server of the app assistant: read-only tools over the app data, the same data that the API serves.

DETAILS >>>
Every tool reads through suva.api.repository and suva.api.store, so the assistant sees what the expert sees in the
app; the case-law tools are those of suva.graph.server. No tool writes: the assistant never records a decision or
starts a job. SUVA_DATABASE_URL selects the database. With SUVA_ASSISTANT_TRACE set, each call appends one JSON line
(tool, arguments, start, end, status, a short result) to that file, so the app shows the steps while the turn runs.

Usage: python -m suva.assistant.server
"""

import json
import os
import time
from collections import Counter
from collections.abc import Callable
from datetime import date
from functools import cache, wraps
from pathlib import Path
from typing import Annotated, Final, Literal

from mcp.server import MCPServer
from pydantic import BaseModel, Field

from suva.api.models import (
    DecisionOutput,
    Gist,
    Grade,
    GradeCounts,
    Knowledge,
    LoggedAction,
    Paragraph,
    Reason,
    RulingRow,
    Summary,
    Why,
)
from suva.api.repository import Repository, case_id
from suva.api.store import Store
from suva.assistant.harness import Language
from suva.caselaw import Signal, SignalKind
from suva.db import engine
from suva.gist import Angle
from suva.graph import server as graph
from suva.graph.movement import HoldingVerdict
from suva.shortlist import Branch

GUIDE: Final = Path(__file__).with_name("guide.md")
MAX_ROWS: Final = 50
MAX_TRACE_RESULT: Final = 20_000  # characters of a tool result in the trace
MONTHS: Final[dict[Language, list[str]]] = {
    "de": [
        "Januar",
        "Februar",
        "März",
        "April",
        "Mai",
        "Juni",
        "Juli",
        "August",
        "September",
        "Oktober",
        "November",
        "Dezember",
    ],
    "fr": [
        "janvier",
        "février",
        "mars",
        "avril",
        "mai",
        "juin",
        "juillet",
        "août",
        "septembre",
        "octobre",
        "novembre",
        "décembre",
    ],
    "en": [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ],
}

server = MCPServer(
    "suva-app",
    instructions="The data of the Precedent app: the Federal Supreme Court rulings of each quarter with their grade "
    "for Suva (1 to 4; grades 3 and 4 are accepted, 1 and 2 rejected), the legal reason for each grade, the gists "
    "of rejected rulings near Suva's areas, the case-law signals, the statements of the court and summaries, the "
    "decisions of Suva's experts, and the user guide of the app.",
)


class RulingBrief(BaseModel):
    """A ruling in a list: enough to count, filter, name and judge it. `ruling` gives the rest."""

    id: str
    case: str
    decided: str
    published: str | None
    area: str
    subject: str
    branch: str
    grade: Grade  # the expert's grade when an expert changed it, else the grade of the system
    system_grade: Grade
    reason: Reason | None  # why a rule rejects the ruling
    why: str | None  # the legal reason for the grade, in the language that the call asks for; None for grade 1
    check: bool  # the flag "Check": a rejected ruling whose gist sees a direct angle for Suva
    suva_angle: Angle | None  # the angle for Suva that the gist of a rejected ruling sees
    bge_planned: bool  # planned for publication as a leading case (BGE)
    signals: list[SignalKind]  # how the ruling relates to case law, the strongest first
    moves_case_law: bool  # the court changes or specifies case law (a case-law alert); a BGE mark alone does not


class RulingList(BaseModel):
    total: int  # rulings that match; `rulings` holds the first MAX_ROWS
    rulings: list[RulingBrief]


def traced[**P, R](tool: Callable[P, R]) -> Callable[P, R]:
    """Append each call of the tool to SUVA_ASSISTANT_TRACE (see the module docstring)."""

    name = getattr(tool, "__name__", "tool")

    @wraps(tool)
    def call(*args: P.args, **kwargs: P.kwargs) -> R:
        path = os.environ.get("SUVA_ASSISTANT_TRACE")
        start = time.time_ns() // 1_000_000
        status, result = "error", None
        try:
            result = tool(*args, **kwargs)
            status = "done"
            return result
        finally:
            if path:
                event = {
                    "tool": name,
                    "arguments": kwargs,
                    "start_ms": start,
                    "end_ms": time.time_ns() // 1_000_000,
                }
                with open(path, "a", encoding="utf-8") as trace:
                    content = json.dumps(result, default=lambda o: o.model_dump(mode="json"), ensure_ascii=False)[
                        :MAX_TRACE_RESULT
                    ]
                    event |= {"status": status, "summary": brief(result), "result": content}
                    trace.write(json.dumps(event, default=str) + "\n")

    return call


def brief(result: object) -> str:
    """A few words on a tool result for the trace."""
    if isinstance(result, RulingList):
        return f"{result.total} rulings"
    if isinstance(result, list):
        return f"{len(result)} items"
    if isinstance(result, RulingView):
        return f"{result.case}: grade {result.grade}"
    return ""


Quarter = Annotated[str, Field(description='A quarter, for example "2026-Q2".')]
RulingId = Annotated[str, Field(description='A case number: "8C_107/2026" or "8C_107-2026".')]
IsoDate = Annotated[str, Field(description="An ISO date (YYYY-MM-DD). Empty for no limit.")]


@cache
def repository() -> Repository:
    return Repository(engine())


class QuarterBrief(BaseModel):
    """A quarter of the app with the range of its data."""

    id: str  # "2026-Q2"
    name: dict[Language, str]  # the name that the app shows, "April - June 2026" with an en dash
    rulings: int
    counts: GradeCounts  # by the grade in force: the expert's grade when an expert changed it
    first_decided: str  # ISO dates of the rulings of the quarter
    last_decided: str
    first_published: str | None
    last_published: str | None


@server.tool()
@traced
def quarters() -> list[QuarterBrief]:
    """The quarters in the app, newest first: the name that the app shows in each language, the number of rulings of
    each grade in force, and the first and last decision and publication dates of their rulings. The app holds no
    rulings outside these dates."""
    experts = {case: decision.grade for case, decision in expert_decisions().items() if decision.grade}
    briefs = []
    for quarter in repository().quarter_ids():
        rows = repository().rows(quarter)
        decided = sorted(row.decided for row in rows)
        published = sorted(row.published for row in rows if row.published)
        grades = Counter(experts.get(row.case, row.grade) for row in rows)
        year, first = int(quarter[:4]), 3 * int(quarter[-1]) - 2
        briefs.append(
            QuarterBrief(
                id=quarter,
                name={
                    lang: f"{months[first - 1]} \u2013 {months[first + 1]} {year}" for lang, months in MONTHS.items()
                },
                rulings=len(rows),
                counts=GradeCounts(grade_4=grades[4], grade_3=grades[3], grade_2=grades[2], grade_1=grades[1]),
                first_decided=decided[0],
                last_decided=decided[-1],
                first_published=published[0] if published else None,
                last_published=published[-1] if published else None,
            )
        )
    return briefs


def searchable(row: RulingRow, why: Why | None) -> str:
    """The text that the filter `text` of rulings searches: the case, the area, the subject, what the ruling decides
    and the legal reason."""
    reasons = f"{why.why_de} {why.why_fr}" if why else ""
    return f"{row.case} {row.area} {row.subject} {row.contribution or ''} {reasons}".casefold()


@server.tool()
@traced
def rulings(
    quarter: Quarter,
    grade: Annotated[Grade | None, Field(description="Only this grade (1 to 4).")] = None,
    relevant: Annotated[bool | None, Field(description="True: grades 3 and 4. False: grades 1 and 2.")] = None,
    reason: Annotated[Reason | None, Field(description="Only this reason of the system grade.")] = None,
    branch: Annotated[Branch | None, Field(description="Only this insurance branch.")] = None,
    published_from: IsoDate = "",
    decided_from: IsoDate = "",
    decided_to: IsoDate = "",
    text: Annotated[
        str,
        Field(
            description='A word in the case number, area, subject or legal content, in German or French ("Meniskus").'
        ),
    ] = "",
    check: Annotated[bool | None, Field(description='True: only the rejected rulings with the flag "Check".')] = None,
    suva_angle: Annotated[
        bool | None, Field(description="True: only the rejected rulings whose gist sees a direct or indirect angle.")
    ] = None,
    moves_case_law: Annotated[
        bool | None, Field(description="True: only the rulings in which the court changes or specifies case law.")
    ] = None,
    bge: Annotated[
        Literal["suva", "all"] | None,
        Field(
            description='Only the planned leading cases (BGE): "suva" in accident and invalidity insurance, "all" in every area.'
        ),
    ] = None,
    language: Annotated[
        Literal["de", "fr"], Field(description="Language of `why`: fr for a French answer, de for the others.")
    ] = "de",
    order: Annotated[
        Literal["app", "published"],
        Field(description='"app": the order of the list; "published": newest publication first.'),
    ] = "app",
    offset: Annotated[int, Field(description="The first row to give (50 rows per call).")] = 0,
) -> RulingList:
    """The rulings of a quarter ("2026-Q2") in the app's order (accepted first), filtered, each with its legal
    reason for the grade (`why`). `grade` and `relevant` use the expert's grade when an expert changed it.
    `relevant` true gives grades 3 and 4 (the app's filter "Accepted", de "Angenommen", fr "Retenus"); grade
    2 is the filter "Worth a look" (de "Prüfenswert", fr "À examiner"). `check` gives the rulings with the flag "Check" (de "Prüfen", fr "À vérifier"):
    rejected, and the gist sees a direct angle for Suva. `suva_angle` gives the app's filter "Suva angle" (de
    "Suva-Bezug", fr "Lien avec la Suva"). `moves_case_law` gives the alerts of the page "Case-law changes": the court
    changes or specifies case law. `bge` gives the planned leading cases: "suva" those in Suva's areas (the answer to "which rulings of
    this quarter become BGE"), "all" only when the expert asks for every area. A BGE mark alone is no alert.
    `published_from`, `decided_from` and `decided_to` are ISO dates; `text` matches the case number, area, subject,
    text, statements of the court and legal reason (any case; the content is German or French, so search with a German
    or French word, and try a second word when the first gives nothing). Gives 50 rulings from `offset` and the total."""
    needle = text.casefold()
    mentioned = repository().mentioning(text) if text else set()
    experts = {case: decision.grade for case, decision in expert_decisions().items() if decision.grade}
    whys = repository().whys()
    rows = []
    for row in repository().rows(quarter):
        effective = experts.get(row.case, row.grade)
        angled = effective <= 2 and row.angle in ("direct", "indirect")
        flagged = effective <= 2 and row.angle == "direct"
        if (
            (grade is None or effective == grade)
            and (relevant is None or (effective >= 3) == relevant)
            and (reason is None or row.reason == reason)
            and (branch is None or row.branch == branch)
            and (not published_from or (row.published or "") >= published_from)
            and (not decided_from or row.decided >= decided_from)
            and (not decided_to or row.decided <= decided_to)
            and (not needle or row.case in mentioned or needle in searchable(row, whys.get(row.case)))
            and (check is None or flagged == check)
            and (suva_angle is None or angled == suva_angle)
            and (moves_case_law is None or row.alert == moves_case_law)
            and (bge is None or (row.bge_planned if bge == "all" else any(s.kind == "leading" for s in row.signals)))
        ):
            why = whys.get(row.case)
            extra = {
                "grade": effective,
                "system_grade": row.grade,
                "why": (why.why_fr if language == "fr" else why.why_de) if why else None,
                "check": flagged,
                "suva_angle": row.angle,
                "signals": [signal.kind for signal in row.signals],
                "moves_case_law": row.alert,
            }
            rows.append(RulingBrief.model_validate(row.model_dump() | extra))
    return RulingList(
        total=len(rows),
        rulings=(sorted(rows, key=lambda r: r.published or "", reverse=True) if order == "published" else rows)[
            offset : offset + MAX_ROWS
        ],
    )


class Rejections(BaseModel):
    rejected: int  # the rulings of grade 1 or 2 of the system
    reasons: dict[Reason, int]  # the rejected rulings for each reason, most frequent first


@server.tool()
@traced
def exclusions(quarter: Quarter) -> Rejections:
    """The rejected rulings of a quarter ("2026-Q2", grade 1 or 2 of the system) and the number for each reason,
    most frequent first. The reasons in words: other_area "other area of law, Suva not a party, UVG/UVV not cited",
    not_entered "no decision on the merits: inadmissible", struck_off "no decision on the merits: written off",
    single_judge "decision by a single judge", low_score "too far from Suva's areas", not_scored "not assessed". A
    rejected ruling without a reason is just below acceptance."""
    rows = repository().rows(quarter)
    counts = Counter(row.reason for row in rows if row.reason)
    return Rejections(rejected=sum(row.grade <= 2 for row in rows), reasons=dict(counts.most_common()))


class RulingView(BaseModel):
    """One ruling as the expert reads it in the app, without its text."""

    id: str
    case: str
    decided: str
    published: str | None
    language: str
    chamber_name: str
    area: str
    subject: str
    parties: str
    lower_court: str
    outcome: str
    operative_part: str
    branch: str
    bench: int
    suva_party: bool
    bge_planned: bool
    grade: Grade  # the expert's grade when an expert changed it, else the grade of the system
    system_grade: Grade
    expert_note: str | None  # the expert's note on the grade
    reason: Reason | None  # why a rule rejects the ruling
    why: Why | None  # the legal reason for the grade, German and French; None for grade 1
    check: bool  # the flag "Check": a rejected ruling whose gist sees a direct angle for Suva
    gist: Gist | None  # for a rejected ruling near Suva's areas; question, holding and suva_note are German
    signals: list[Signal]  # how the ruling relates to case law, with the words of the court
    moves_case_law: bool  # the court changes or specifies case law (a case-law alert); a BGE mark alone does not
    movement: list[HoldingVerdict]  # the case-law check of each principal holding
    contribution: str | None  # what the ruling decides
    knowledge: Knowledge | None  # the statements of the court with their quotes
    summary: Summary | None
    laws_cited: dict[str, int]
    precedents_cited: list[str]


VIEW_FIELDS: Final = set(RulingView.model_fields) - {"grade", "system_grade", "expert_note", "check", "moves_case_law"}


@server.tool()
@traced
def ruling(ruling_id: RulingId) -> RulingView | None:
    """One ruling ("8C_107-2026" or "8C_107/2026") without its text: the grade in force and its legal reason
    (`why`), the expert's note, the gist and the flag "Check" of a rejected ruling, the case-law signals and check,
    the statements of the court and the summaries."""
    detail = repository().detail(case_id(ruling_id))
    if detail is None:
        return None
    decision = expert_decisions().get(detail.case)
    grade = decision.grade if decision and decision.grade else detail.grade
    extra = {
        "grade": grade,
        "system_grade": detail.grade,
        "expert_note": decision.note if decision else None,
        "check": grade <= 2 and detail.angle == "direct",
        "moves_case_law": detail.alert,
    }
    return RulingView.model_validate(detail.model_dump(include=VIEW_FIELDS) | extra)


@server.tool()
@traced
def considerations(
    ruling_id: RulingId,
    reference: Annotated[str, Field(description='A consideration ("E. 4") or "Sachverhalt" for the facts.')],
) -> list[Paragraph]:
    """The paragraphs of a ruling under a reference ("E. 4" gives E. 4, E. 4.1, …; "Sachverhalt" the facts)."""
    detail = repository().detail(case_id(ruling_id))
    if detail is None:
        return []
    return [p for p in detail.paragraphs if p.reference == reference or p.reference.startswith(f"{reference}.")]


class TeamEvent(BaseModel):
    """One step of the team on a ruling. "system_grade": the expert set the ruling back to the grade of the system."""

    at: str  # ISO date and time (UTC)
    kind: Literal["grade", "system_grade", "edit", "approve", "unapprove", "request_summary", "action"]
    grade: Grade | None  # the expert's grade of a "grade" step
    language: Literal["de", "fr"] | None  # the summary that an "edit" step changed
    action: LoggedAction | None
    note: str | None


TEAM_EVENT_FIELDS: Final = set(TeamEvent.model_fields)


class TeamDecision(BaseModel):
    """What the team decided on one ruling, and the steps that led there."""

    case: str
    id: str
    quarter: str | None  # the quarter of the decision date; None for a ruling outside the quarters of the app
    subject: str
    grade: Grade | None  # the grade in force: the expert's grade, else the grade of the system
    system_grade: Grade | None  # None for a ruling outside the quarters of the app
    expert_grade: bool  # an expert's grade is in force
    note: str | None  # the expert's note on the grade in force
    summary_edited: list[Literal["de", "fr"]]
    approved_at: str | None
    summary_requested_at: str | None
    history: list[TeamEvent]


@server.tool()
@traced
def decisions(quarter: Quarter = "", since: IsoDate = "") -> list[TeamDecision]:
    """What the team decided: each ruling on which an expert took a step, with the grade in force (the expert's
    grade, or the grade of the system when the expert set the ruling back to it), the note, the edited summaries,
    the approval and the steps, oldest first. `quarter` ("2026-Q2", empty for all) keeps the rulings decided in that
    quarter; `since` (ISO date) keeps the rulings with a step on or after that date."""
    rows = {row.case: (q, row) for q in repository().quarter_ids() for row in repository().rows(q)}
    team = []
    for case, events in Store(engine()).events().items():
        steps, graded = [], False
        for event in events:
            if event.kind == "grade" and event.grade is None:
                if not graded:
                    continue  # back to the system grade without an expert grade in force: no change
                graded, kind = False, "system_grade"
            else:
                graded, kind = graded or event.kind == "grade", event.kind
            steps.append(TeamEvent.model_validate(event.model_dump(include=TEAM_EVENT_FIELDS) | {"kind": kind}))
        found, row = rows.get(case, (None, None))
        if not steps or (quarter and found != quarter) or (since and all(s.at[:10] < since for s in steps)):
            continue
        decision = Store.fold(case, case_id(case), events)
        system = row.grade if row else None
        team.append(
            TeamDecision(
                case=case,
                id=case_id(case),
                quarter=found,
                subject=row.subject if row else "",
                grade=decision.grade or system,
                system_grade=system,
                expert_grade=decision.grade is not None,
                note=decision.note,
                summary_edited=[lang for lang, text in (("de", decision.text_de), ("fr", decision.text_fr)) if text],
                approved_at=decision.approved_at,
                summary_requested_at=decision.summary_requested_at,
                history=steps,
            )
        )
    return team


def expert_decisions() -> dict[str, DecisionOutput]:
    store = Store(engine())
    return {case: store.fold(case, case_id(case), history) for case, history in store.events().items()}


@server.tool()
@traced
def app_guide() -> str:
    """The user guide of the app: its pages, the grades and reasons, how the shortlist is made, and how to work
    with a ruling."""
    return GUIDE.read_text(encoding="utf-8")


@server.tool()
@traced
def today() -> str:
    """Today's date (ISO)."""
    return date.today().isoformat()


server.tool()(traced(graph.line))
server.tool()(traced(graph.cited_by))
server.tool()(traced(graph.precedent))
server.tool()(traced(graph.search_holdings))


if __name__ == "__main__":
    server.run("stdio")

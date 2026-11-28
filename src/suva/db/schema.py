"""The database of the app: the rulings with the outputs of the pipeline, and the work of the experts.

DETAILS >>>
Pipeline tables hold what `make db-load` reads from the pipeline files (and what a job writes for one ruling):
objects of the pipeline stay JSONB documents in their pipeline shape, and the few fields that a list needs are
columns, computed when the row is written. App tables hold the decision events and the jobs. Change the schema only
with a migration (`make db-revision`), never by hand.
"""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, false
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Ruling(Base):
    """A ruling of the Federal Supreme Court (data/rulings/rulings.jsonl)."""

    __tablename__ = "rulings"

    case: Mapped[str] = mapped_column(String, primary_key=True)
    quarter: Mapped[str] = mapped_column(String, index=True)  # "2026 Q2", the quarter of the decision date
    label: Mapped[str] = mapped_column(String, server_default="unknown")  # Suva's label (suva.rulings.Label)
    decided: Mapped[date] = mapped_column(Date)
    published: Mapped[str | None] = mapped_column(String)
    language: Mapped[str] = mapped_column(String)
    chamber_name: Mapped[str] = mapped_column(String)
    area: Mapped[str] = mapped_column(String)
    subject: Mapped[str] = mapped_column(Text)
    lower_court: Mapped[str] = mapped_column(Text)
    parties: Mapped[str] = mapped_column(Text)
    judges: Mapped[str] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(String)
    operative_part: Mapped[str] = mapped_column(Text)
    suva_party: Mapped[bool] = mapped_column(Boolean)
    laws_cited: Mapped[dict] = mapped_column(JSONB)
    precedents_cited: Mapped[list] = mapped_column(JSONB)
    bger_url: Mapped[str] = mapped_column(String)
    simplified: Mapped[bool] = mapped_column(Boolean)  # decided in the simplified procedure (Art. 109 BGG)
    text: Mapped[str] = mapped_column(Text)
    # Computed from the text when the row is written (suva.trends, suva.caselaw), so a list does not read the text.
    topic: Mapped[str] = mapped_column(String, server_default="other")
    evidence_weighed: Mapped[bool] = mapped_column(Boolean, server_default=false())  # the court weighs a report
    evidence_rejected: Mapped[str | None] = mapped_column(String)  # the kind of report that it rejects
    signals: Mapped[list] = mapped_column(JSONB, server_default="[]")  # the wording signals of a candidate
    near: Mapped[bool] = mapped_column(Boolean, server_default=false())  # near Suva's areas (suva.gist.near)


class Extraction(Base):
    """The Knowledge objects of a ruling (suva.knowledge)."""

    __tablename__ = "extractions"

    case: Mapped[str] = mapped_column(ForeignKey("rulings.case"), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSONB)
    novelty: Mapped[str] = mapped_column(String)
    changed: Mapped[bool] = mapped_column(Boolean)  # a principal rule changes case law
    source: Mapped[str] = mapped_column(String, default="pipeline")  # "pipeline" or "job"


class Assessment(Base):
    """The relevance agent's assessment and the shortlist score (suva.relevance)."""

    __tablename__ = "assessments"

    case: Mapped[str] = mapped_column(ForeignKey("rulings.case"), primary_key=True)
    quarter: Mapped[str] = mapped_column(String, index=True)
    score: Mapped[float] = mapped_column(Float)
    payload: Mapped[dict] = mapped_column(JSONB)


class TriageCheck(Base):
    """The triage harness's decision (suva.triage)."""

    __tablename__ = "triage_checks"

    case: Mapped[str] = mapped_column(ForeignKey("rulings.case"), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSONB)


class MovementCheck(Base):
    """The case-law check of each principal holding (suva.graph.movement)."""

    __tablename__ = "movement_checks"

    case: Mapped[str] = mapped_column(ForeignKey("rulings.case"), primary_key=True)
    holdings: Mapped[list] = mapped_column(JSONB)
    departs: Mapped[bool] = mapped_column(Boolean)


class Summary(Base):
    """The German and French summary of a ruling (suva.summary)."""

    __tablename__ = "summaries"

    case: Mapped[str] = mapped_column(ForeignKey("rulings.case"), primary_key=True)
    text_de: Mapped[str] = mapped_column(Text)
    text_fr: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String, default="pipeline")


class Submission(Base):
    """The place of a ruling in the submitted list of its quarter (data/shortlist/<quarter>.txt)."""

    __tablename__ = "submissions"

    case: Mapped[str] = mapped_column(ForeignKey("rulings.case"), primary_key=True)
    quarter: Mapped[str] = mapped_column(String, index=True)
    rank: Mapped[int] = mapped_column(Integer)


class Publication(Base):
    """The first bger.ch daily list that names a ruling (data/bger/lists). A listed case may be missing from rulings."""

    __tablename__ = "publications"

    case: Mapped[str] = mapped_column(String, primary_key=True)
    decided: Mapped[date] = mapped_column(Date, index=True)
    published: Mapped[date] = mapped_column(Date)


class Event(Base):
    """One decision of an expert (suva.api.store). A reset has no case."""

    __tablename__ = "events"
    __table_args__ = (Index("events_case", "case"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case: Mapped[str | None] = mapped_column(ForeignKey("rulings.case"))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    kind: Mapped[str] = mapped_column(String)
    payload: Mapped[dict] = mapped_column(JSONB)
    undone: Mapped[bool] = mapped_column(Boolean, default=False)


class Job(Base):
    """Work of the pipeline on one ruling, on an expert's request (suva.api.jobs)."""

    __tablename__ = "jobs"
    __table_args__ = (Index("jobs_case", "case"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case: Mapped[str] = mapped_column(ForeignKey("rulings.case"))
    kind: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)


class AssistantTurn(Base):
    """One question to the app assistant and its answer, with every tool call (suva.api.assistant)."""

    __tablename__ = "assistant_turns"
    __table_args__ = (Index("assistant_turns_conversation", "conversation"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation: Mapped[str] = mapped_column(String)
    question: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String)
    quarter: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    output: Mapped[dict | None] = mapped_column(JSONB)  # suva.assistant.harness.AssistantOutput
    steps: Mapped[list] = mapped_column(JSONB, default=list)  # the tool calls, from the trace of the run
    transcript: Mapped[list] = mapped_column(JSONB, default=list)  # the FX session: model and tool messages
    error: Mapped[str | None] = mapped_column(Text)


class Gist(Base):
    """The gist of an excluded ruling near Suva's areas (suva.gist); `blocked` when the endpoint refused the call."""

    __tablename__ = "gists"

    case: Mapped[str] = mapped_column(ForeignKey("rulings.case"), primary_key=True)
    payload: Mapped[dict | None] = mapped_column(JSONB)
    blocked: Mapped[bool] = mapped_column(Boolean, default=False)


class DataVersion(Base):
    """One row: a new random version at each write of pipeline data (suva.db.load.upsert) and of the saved rules of the
    grade. The API caches the rows of a quarter for each version (suva.api.repository.cached_rows)."""

    __tablename__ = "data_version"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[str] = mapped_column(String)


class RuleSettings(Base):
    """One row, when the experts saved their own rules of the grade (suva.api.routers.rules): the points of each
    feature of the baseline and the two thresholds. Without the row, the grade uses the rules of the pipeline."""

    __tablename__ = "rule_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    features: Mapped[dict[str, float]] = mapped_column(JSONB)
    cut_off: Mapped[float] = mapped_column(Float)
    review_from: Mapped[float] = mapped_column(Float)
    saved: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Why(Base):
    """The legal reason for the grade of a ruling, in German and French (suva.why)."""

    __tablename__ = "whys"

    case: Mapped[str] = mapped_column(ForeignKey("rulings.case"), primary_key=True)
    why_de: Mapped[str] = mapped_column(Text)
    why_fr: Mapped[str] = mapped_column(Text)


class LawVersion(Base):
    """A consolidated version of a watched act on Fedlex, with its articles (suva.lawwatch). The version date is the
    date in force; a future date is an adopted change that is not in force yet."""

    __tablename__ = "law_versions"

    act: Mapped[str] = mapped_column(String, primary_key=True)  # "UVG"
    version: Mapped[date] = mapped_column(Date, primary_key=True)
    title_de: Mapped[str] = mapped_column(Text)
    title_fr: Mapped[str] = mapped_column(Text)
    articles: Mapped[dict] = mapped_column(JSONB)  # article number → {"de": LawSide, "fr": LawSide}
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LawChange(Base):
    """One paragraph that a version of a watched act adds, changes or removes, against the version before it."""

    __tablename__ = "law_changes"
    __table_args__ = (Index("law_changes_version", "act", "version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    act: Mapped[str] = mapped_column(String)
    version: Mapped[date] = mapped_column(Date)
    article: Mapped[str] = mapped_column(String)
    paragraph: Mapped[str] = mapped_column(String)  # "" when the article has no numbered paragraphs
    kind: Mapped[str] = mapped_column(String)  # "added", "changed", "removed"
    de_before: Mapped[str] = mapped_column(Text)
    de_after: Mapped[str] = mapped_column(Text)
    fr_before: Mapped[str] = mapped_column(Text)
    fr_after: Mapped[str] = mapped_column(Text)


class ParliamentItem(Base):
    """Open business of the Federal Assembly that names a watched act (suva.lawwatch). Each refresh replaces the rows."""

    __tablename__ = "parliament_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)  # the business ID of the Federal Assembly
    number: Mapped[str] = mapped_column(String)  # "25.3590"
    kind: Mapped[str] = mapped_column(String)
    title_de: Mapped[str] = mapped_column(Text)
    title_fr: Mapped[str] = mapped_column(Text)
    status_de: Mapped[str] = mapped_column(Text)
    status_fr: Mapped[str] = mapped_column(Text)
    submitted: Mapped[date] = mapped_column(Date)
    acts: Mapped[list] = mapped_column(JSONB)


class LawCheck(Base):
    """One refresh of the law watch: when it ran, and how many queries and downloads it needed."""

    __tablename__ = "law_checks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    queries: Mapped[int] = mapped_column(Integer)
    downloads: Mapped[int] = mapped_column(Integer)

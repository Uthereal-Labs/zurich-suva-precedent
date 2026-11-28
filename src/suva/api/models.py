"""API models: what the web app reads (`…Output`) and sends (`…Input`).

DETAILS >>>
These models are the contract: `make openapi` turns them into `src/web/openapi.json` and the TypeScript types. Nested
models of the pipeline (triage check, movement verdicts, term sheet) are reused as they are, so a pipeline change shows
in the contract. A field that is always present has no default; `None` means the pipeline has no value yet.
"""

from datetime import date, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from suva.caselaw import Signal
from suva.gist import Angle
from suva.graph.movement import HoldingVerdict
from suva.knowledge.models import ClaimKind, Force, Scope
from suva.lawwatch import ChangeKind
from suva.shortlist import FEATURE_POINTS, Branch, FeatureName
from suva.trends import Topic, Trends
from suva.triage.harness import TriageOutput


class APIOutput(BaseModel):
    """Base of every response model. A field with a default is still required in the spec: the server always sends
    it, so the client does not check for a missing value."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)


class APIInput(BaseModel):
    """Base of every request body: an unknown field is an error."""

    model_config = ConfigDict(extra="forbid")


Grade = Literal[1, 2, 3, 4]
"""The relevance of a ruling for Suva: 3 and 4 are accepted (the submitted list), 1 and 2 are rejected."""
GradeBasis = Literal["include_rule", "triage_keep", "triage_not_kept", "review_band", "gist_angle", "near", "far"]
"""Why the pipeline gives its grade (suva.api.repository.Repository.grade)."""
Reason = Literal["other_area", "not_entered", "struck_off", "single_judge", "low_score", "not_scored"]
Novelty = Literal["restated", "specified", "new", "changed"]
Outcome = Literal["dismissed", "allowed", "partly_allowed", "not_entered", "struck_off", "other"]
Language = Literal["de", "fr", "it"]
ListFilter = Literal["relevant", "look", "angle", "all"]
"""The filters of the Briefing: relevant = accepted (grade 3 or 4), look = grade 2, angle = rejected (grade 1 or 2)
with a direct or indirect gist angle, all."""


class GradeCounts(APIOutput):
    grade_4: int
    grade_3: int
    grade_2: int
    grade_1: int


class QuarterOutput(APIOutput):
    id: str  # "2026-Q2"
    label: str  # "2026 Q2"
    rulings: int
    counts: GradeCounts  # by the grade of the pipeline
    cut_off: float
    score_scale: float  # the highest score without an include rule (baseline 1 + agent weight)


class RulingRow(APIOutput):
    """One ruling of the quarter, as the lists show it. Every ruling is listed, also the excluded ones."""

    case: str
    id: str  # the case number in a URL: "8C_104-2024"
    decided: str
    published: str | None
    language: Language
    chamber: str
    area: str
    subject: str
    outcome: Outcome
    bench: int
    branch: Branch
    suva_party: bool
    bge_planned: bool
    simplified: bool
    grade: Grade  # the grade of the pipeline; an expert's grade is in the decision (DecisionOutput.grade)
    basis: GradeBasis
    reason: Reason | None  # why the rules or the score exclude a ruling
    rule: str | None  # the rule of suva.shortlist that decided, if any
    baseline: float  # the score of the rules and features alone (suva.shortlist.baseline_score)
    score: float | None  # None: not scored (excluded by a rule)
    rank: int | None  # place in the submitted list (1 = first); None when not shortlisted
    triage: Literal["keep", "leave_out", "unsure"] | None  # the triage harness's decision, when it ran
    near: bool  # near Suva's areas without a model (suva.gist.near)
    angle: Angle | None  # the angle for Suva of the gist, when the ruling has one
    assessed: bool
    summarised: bool
    novelty: Novelty | None
    case_law_changed: bool
    bger_url: str
    ecli: str  # "ECLI:CH:BGER:2026:8C.104.2024"
    topic: Topic  # suva.trends.topic_of
    signals: list[Signal]  # how the ruling moves case law, with the words of the court; the strongest first
    alert: bool  # a signal moves case law
    laws_cited: dict[str, int]  # act → number of citations
    contribution: str | None  # what the ruling decides, from its Knowledge objects; None until they are extracted


class Feature(APIOutput):
    name: FeatureName
    points: float
    met: bool


class Assessment(APIOutput):
    """The relevance agent (suva.relevance)."""

    relevance: float
    topics: list[str]
    explanation: str
    references: list[str]


class Paragraph(APIOutput):
    id: str
    section: Literal["header", "facts", "considerations", "operative"]
    reference: str  # "E. 4.1"
    text: str


class Quote(APIOutput):
    paragraph: str
    reference: str
    text: str
    verified: bool  # the text is an exact part of the paragraph


class Precedent(APIOutput):
    citation: str
    relation: Literal["cites", "confirms", "specifies", "departs"]


class Claim(APIOutput):
    """One statement of the court, with its quotes (a Knowledge object)."""

    id: str
    kind: ClaimKind
    text: str
    quotes: list[Quote]
    principal: bool
    status: Novelty | None
    scope: Scope | None
    force: Force | None
    norms: list[str]
    concepts: list[str]
    precedents: list[Precedent]


class Knowledge(APIOutput):
    claims: list[Claim]
    gaps: list[str]
    contribution: str
    novelty: Novelty
    transferability: str


class Summary(APIOutput):
    text_de: str
    text_fr: str


class Gist(APIOutput):
    """The gist of an excluded ruling near Suva's areas (suva.gist): enough to decide whether to open it."""

    gist_de: str
    gist_fr: str
    question: str
    holding: str
    holding_quote: str
    holding_reference: str
    verified: bool  # the quote is a part of the text
    suva_angle: Angle
    suva_note: str


class Why(APIOutput):
    """The legal reason for the grade (suva.why), for grades 2 to 4."""

    why_de: str
    why_fr: str


class RulingDetail(RulingRow):
    """One ruling with everything that the reading pane shows."""

    chamber_name: str
    lower_court: str
    parties: str
    judges: str
    operative_part: str
    precedents_cited: list[str]
    features: list[Feature]
    assessment: Assessment | None
    check: TriageOutput | None  # the triage harness (suva.triage)
    movement: list[HoldingVerdict]  # the case-law check of each principal holding (suva.graph.movement)
    knowledge: Knowledge | None
    summary: Summary | None
    gist: Gist | None  # for an excluded ruling near Suva's areas
    why: Why | None  # the legal reason for the grade; grade 1 has a fixed sentence in the app
    paragraphs: list[Paragraph]


Action = Literal["team", "export"]
LoggedAction = Action | Literal["kb", "process", "guideline"]  # steps of earlier versions of the app


class GradeInput(APIInput):
    """The expert's own grade of a ruling; `None` returns to the grade of the system."""

    kind: Literal["grade"]
    grade: Grade | None
    note: str | None = None


class EditInput(APIInput):
    """The expert's text of one summary."""

    kind: Literal["edit"]
    language: Literal["de", "fr"]
    text: str


class ApproveInput(APIInput):
    kind: Literal["approve", "unapprove"]


class RequestInput(APIInput):
    """Ask for the summary of a ruling (the jobs endpoint records it)."""

    kind: Literal["request_summary"]
    note: str | None = None


class ActionInput(APIInput):
    """A step after the approval; `note` is what the expert wrote, for example the message to a team."""

    kind: Literal["action"]
    action: Action
    note: str | None = None


EventInput = Annotated[GradeInput | EditInput | ApproveInput | RequestInput | ActionInput, Field(discriminator="kind")]
EventKind = Literal["grade", "edit", "approve", "unapprove", "request_summary", "action", "reset"]


class EventOutput(APIOutput):
    """One entry of the history of a ruling. The app writes its text from `kind` and the fields."""

    id: int
    at: str  # ISO date and time (UTC)
    kind: EventKind
    grade: Grade | None = None
    language: Literal["de", "fr"] | None = None
    action: LoggedAction | None = None
    note: str | None = None
    text: str | None = None  # the text of an edit


class AnnotationInput(APIInput):
    """A highlight or a comment on one paragraph of the original ruling. A highlight has the quote and its place in
    the paragraph text; a comment has a note; a comment on a highlight has both."""

    paragraph: str  # the id of the paragraph ("p12")
    quote: str | None = None
    start: int | None = Field(None, ge=0)  # the place of the quote in the paragraph text
    end: int | None = Field(None, ge=0)
    note: str | None = None

    @model_validator(mode="after")
    def complete(self) -> Self:
        if not (self.quote or self.note):
            raise ValueError("Give a quote, a note or both.")
        if (self.start is None) != (self.end is None) or (
            self.start is not None and self.end is not None and self.end <= self.start
        ):
            raise ValueError("Give the start and the end of the quote, the end after the start.")
        return self


class AnnotationOutput(APIOutput):
    """One highlight or comment on a paragraph, as an expert saved it. Every expert sees it."""

    id: int
    at: str  # ISO date and time (UTC)
    paragraph: str
    quote: str | None
    start: int | None
    end: int | None
    note: str | None


class DecisionOutput(APIOutput):
    """What the experts decided on a ruling: the current state and the history it comes from."""

    case: str
    id: str
    grade: Grade | None  # the expert's grade; `None`: the grade of the pipeline stands
    note: str | None
    text_de: str | None  # the expert's text; `None`: the pipeline's summary stands
    text_fr: str | None
    approved_at: str | None
    summary_requested_at: str | None
    actions: list[LoggedAction]
    history: list[EventOutput]


class ResetOutput(APIOutput):
    """A reset of all decisions; undo it with its event id."""

    event_id: int


class RuleFeature(APIOutput):
    name: FeatureName
    points: float


class QuarterMeasure(APIOutput):
    """The score against Suva's list of a labelled quarter. The examples of the scorer are not scored and not
    counted."""

    quarter: str  # "2026 Q1"
    relevant: int  # the rulings on Suva's list
    selected: int  # the accepted rulings (grade 3 or 4)
    found: int  # the selected rulings on Suva's list
    recall: float
    precision: float
    f2: float  # recall weighs four times precision


class ExclusionCheck(APIOutput):
    """The rulings of the labelled quarters that a rule excludes, and how many of them are on Suva's list."""

    quarters: list[str]
    excluded: int
    relevant: int


class BranchShare(APIOutput):
    """The rulings of a branch in the labelled quarters that no rule excludes, and how many Suva kept."""

    branch: Branch
    rulings: int
    kept: int


class RulesOutput(APIOutput):
    """The shortlist rules: the features with their points, the thresholds, and their measures on Suva's lists."""

    features: list[RuleFeature]
    cut_off: float
    review_from: float
    saved: bool  # the experts saved their own rules; else the rules of the pipeline apply
    score_scale: float
    feature_cap: float  # the features together count at most this much
    agent_weight: float  # the relevance of the agent counts with this weight
    measures: list[QuarterMeasure]
    exclusions: ExclusionCheck
    branches: list[BranchShare]


class RulesInput(APIInput):
    """The rules of the grade that the experts save: the points of each feature and the two thresholds."""

    features: dict[FeatureName, Annotated[float, Field(ge=0, le=1)]]
    cut_off: float = Field(..., ge=0, le=1.5)
    review_from: float = Field(..., ge=0, le=1.5)

    @model_validator(mode="after")
    def complete(self) -> Self:
        if set(self.features) != set(FEATURE_POINTS):
            raise ValueError("Give the points of each feature.")
        if self.review_from > self.cut_off:
            raise ValueError("The review threshold is not above the cut-off.")
        return self


class LegalRule(Claim):
    """A rule of law that a ruling of the quarter states (a Knowledge object of kind rule of law), to cite in
    other cases."""

    case: str
    decided: str
    transferability: str  # how far the ruling reaches beyond its case: "direct", "general_part", "indirect", "none"


class ActInForce(APIOutput):
    """The version of a watched act that is in force today (suva.lawwatch)."""

    act: str  # "UVG"
    version: date  # the date in force
    articles: int
    url_de: str  # the version on Fedlex
    url_fr: str


class LawChange(APIOutput):
    """One paragraph that a version of a watched act added, changed or removed. An empty text: the paragraph is
    missing on that side."""

    act: str
    article: str  # "67b"
    paragraph: str  # "1bis"; "" when the article has no numbered paragraphs
    kind: ChangeKind
    in_force: date  # the date of the version
    de_before: str
    de_after: str
    fr_before: str
    fr_after: str
    url_de: str  # the article in this version on Fedlex
    url_fr: str


UpcomingKind = Literal["fedlex", "bill", "initiative", "motion", "postulate", "interpellation"]


class UpcomingItem(APIOutput):
    """An adopted version of a watched act that is not in force yet (Fedlex), or open business of the Federal
    Assembly that names a watched act."""

    id: str
    kind: UpcomingKind
    number: str | None  # the business number ("25.3590"); None for Fedlex
    title_de: str
    title_fr: str
    date: date  # Fedlex: the date in force; Federal Assembly: the date of submission
    status_de: str | None  # the status in the words of the Federal Assembly; None for Fedlex (adopted)
    status_fr: str | None
    acts: list[str]  # the watched acts that it names or changes
    articles: list[str]  # Fedlex: the articles that the version changes
    url_de: str
    url_fr: str


class LawWatchOutput(APIOutput):
    in_force: list[ActInForce]
    recent_changes: list[LawChange]  # the changes of the last two years that are in force, the newest first
    upcoming: list[UpcomingItem]
    checked: datetime | None  # the last refresh; None before the first one


class HealthOutput(APIOutput):
    status: Literal["ok"]


JobKind = Literal["summarise"]
JobStatus = Literal["queued", "running", "done", "failed"]


class JobInput(APIInput):
    """Ask the pipeline to work on one ruling: `summarise` writes its Knowledge objects when it has none, then its
    summaries."""

    kind: JobKind


class JobOutput(APIOutput):
    id: int
    case: str
    kind: JobKind
    status: JobStatus
    created_at: str
    finished_at: str | None
    error: str | None


TurnStatus = Literal["running", "done", "failed"]
Argument = str | float | bool | None


class TurnInput(APIInput):
    """A question to the app assistant. `conversation` groups the turns; the assistant sees the earlier ones."""

    conversation: str = Field(..., min_length=1, max_length=64)
    question: str = Field(..., min_length=1, max_length=2000)
    language: Literal["de", "fr", "en"]
    quarter: str


class StepOutput(APIOutput):
    """One tool call of the assistant."""

    tool: str
    arguments: dict[str, Argument]
    start_ms: int
    end_ms: int
    status: Literal["done", "error"]
    summary: str  # a few words on the result
    result: str  # the result as JSON, cut at 20,000 characters


class CitationOutput(APIOutput):
    ruling: str
    reference: str


class LinkOutput(APIOutput):
    label: str
    ruling: str
    filter: ListFilter | Literal[""]


class AnswerOutput(APIOutput):
    answer: str  # Markdown; [n] marks cite citations[n-1]
    citations: list[CitationOutput]
    links: list[LinkOutput]


class TurnOutput(APIOutput):
    id: int
    conversation: str
    question: str
    status: TurnStatus
    created_at: str
    finished_at: str | None
    steps: list[StepOutput]
    answer: AnswerOutput | None
    error: str | None


class TranscriptEntry(APIOutput):
    """One message of the FX session of a turn: what the model got and gave (for debugging)."""

    at_ms: int
    kind: Literal["user", "assistant", "tool_call", "tool_result"]
    tool: str | None
    text: str


class DayCheck(APIOutput):
    """One bger.ch daily list against the rulings of the quarter: the listed rulings and the ones not loaded."""

    day: str
    listed: int
    found: int
    missing: list[str]


class TrendsOutput(Trends, APIOutput):
    """The trends over every quarter of the corpus (suva.trends)."""

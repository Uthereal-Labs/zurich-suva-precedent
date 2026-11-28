"""Read access to the database: every ruling of a quarter with its grade, and one ruling in full.

DETAILS >>>
A quarter is in the app when it has assessments (the scored candidates of the pipeline). The grade (1 to 4) follows
the pipeline (Repository.grade), with the rules that the experts saved (Rules): their feature points give a new
score from the baseline and the relevance of the scorer. Grades 3 and 4 are accepted: they are the submitted list, so a change of the grade
mapping must not change which rulings are accepted. `rank` is the place in the submitted list. A list reads no ruling text and no Knowledge-object document: the fields it needs are
columns (suva.db.schema). The case-law signals join the stored wording signals with the BGE star, the movement
check and the novelty (suva.caselaw). The legal rules of a quarter read the text and the Knowledge
objects, to place the quotes of each rule. The rows, the legal rules and the trends read only pipeline data: the
process caches them for each data version (schema.DataVersion), which each write of pipeline data changes.
"""

import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from typing import Final, get_args

from sqlalchemy import Engine, String, cast, func, select
from sqlalchemy.orm import Session, load_only

from suva import lawwatch
from suva.api.models import (
    ActInForce,
    Assessment,
    BranchShare,
    Claim,
    DayCheck,
    ExclusionCheck,
    Feature,
    Gist,
    Grade,
    GradeBasis,
    GradeCounts,
    Knowledge,
    LawChange,
    LawWatchOutput,
    LegalRule,
    Paragraph,
    Precedent,
    QuarterMeasure,
    QuarterOutput,
    Quote,
    Reason,
    RulingDetail,
    RulingRow,
    Summary,
    TrendsOutput,
    UpcomingItem,
    Why,
)
from suva.candidates import is_candidate
from suva.caselaw import ALERT, Signal, signals_of
from suva.data_map import quarter_of
from suva.db import schema
from suva.graph.movement import HoldingVerdict
from suva.knowledge.models import ClaimKind
from suva.knowledge.source import split_ruling
from suva.relevance import AGENT_WEIGHT, CUT_OFF, EXAMPLE_OUTPUTS, is_shortlisted, shortlist_score
from suva.shortlist import (
    FEATURE_POINTS,
    Branch,
    FeatureName,
    baseline_features,
    baseline_score,
    bench,
    branch,
    decide,
    f_beta,
)
from suva.trends import build_trends
from suva.triage.harness import TriageOutput

REVIEW_FROM: Final = 0.35
"""Scores from here to the cut-off get grade 2: missing a relevant ruling is worse than one too many."""
ANGLE_ORDER: Final = {"direct": 0, "indirect": 1}
MAX_SUBJECT: Final = 160
SUBJECT_END_RE: Final = re.compile(
    r"\.\s|\s(?=Considérant|in Erwägung|Erwägung|Sachverhalt|Faits|Considerando|Ritenuto)"
)
RULE_REASON: Final[dict[str, Reason]] = {"outside": "other_area", "single_judge": "single_judge"}
LIST_COLUMNS: Final = (
    schema.Ruling.case,
    schema.Ruling.decided,
    schema.Ruling.published,
    schema.Ruling.language,
    schema.Ruling.area,
    schema.Ruling.subject,
    schema.Ruling.judges,
    schema.Ruling.outcome,
    schema.Ruling.suva_party,
    schema.Ruling.laws_cited,
    schema.Ruling.bger_url,
    schema.Ruling.simplified,
    schema.Ruling.topic,
    schema.Ruling.signals,
    schema.Ruling.near,
)
"""The columns of a ruling that Repository.row reads. A list does not load the text and the other large columns."""


def case_id(case: str) -> str:
    """The case number in a URL: "8C_104/2024" → "8C_104-2024"."""
    return case.replace("/", "-")


def ecli(case: str, decided: str) -> str:
    """The European Case Law Identifier: "8C_691/2024" decided in 2026 → "ECLI:CH:BGER:2026:8C.691.2024"."""
    chamber, rest = case.split("_")
    number, year = rest.split("/")
    return f"ECLI:CH:BGER:{decided[:4]}:{chamber}.{number}.{year}"


def case_of_id(ruling_id: str) -> str:
    """The case number of a URL id: "8C_104-2024" → "8C_104/2024"."""
    return "/".join(ruling_id.rsplit("-", 1))


def short_subject(ruling: schema.Ruling) -> str:
    """The subject line. A few short decisions have no subject line, and the parser returns their whole text."""
    if len(ruling.subject) <= MAX_SUBJECT:
        return ruling.subject
    return SUBJECT_END_RE.split(ruling.subject, maxsplit=1)[0][:MAX_SUBJECT].strip(" ,;:") or ruling.area.strip("* ")


def pipeline_view(ruling: schema.Ruling) -> dict:
    """The fields that the rules and features of suva.shortlist read."""
    return {
        "area": ruling.area,
        "outcome": ruling.outcome,
        "judges": ruling.judges,
        "suva_party": ruling.suva_party,
        "laws_cited": ruling.laws_cited,
    }


@dataclass(frozen=True)
class Rules:
    """The rules of the grade: the points of each feature and the two thresholds. The default is the pipeline."""

    features: dict[FeatureName, float] = field(default_factory=lambda: dict(FEATURE_POINTS))
    cut_off: float = CUT_OFF
    review_from: float = REVIEW_FROM
    saved: bool = False  # the experts saved these rules


@dataclass(frozen=True)
class Outputs:
    """The pipeline outputs of one ruling that a list row needs."""

    score: float | None
    relevance: float | None = None  # the relevance of the scorer, from 0 to 1 (suva.relevance)
    triage: TriageOutput | None = None
    rank: int | None = None
    novelty: str | None = None
    changed: bool = False
    departs: bool | None = None
    movement: list[HoldingVerdict] | None = None  # the verdicts of the movement check; None when it did not run
    summarised: bool = False
    near: bool = False
    angle: str | None = None  # the angle for Suva of the gist (suva.gist)
    contribution: str | None = None  # what the ruling decides (suva.knowledge)


@dataclass(frozen=True)
class Graded:
    """The grade of a ruling with its basis, the exclusion reason, the deciding rule and the score."""

    grade: Grade
    basis: GradeBasis
    reason: Reason | None
    rule: str | None
    score: float | None


def list_order(row: RulingRow) -> tuple:
    """The submitted list in its order, then by grade; grade 2 by the angle of the gist, then the near signal; then
    by score."""
    angle = ANGLE_ORDER.get(row.angle or "", 2) if row.grade == 2 else 0
    near = 0 if row.grade == 2 and row.near else 1
    return (row.rank or 10**6, -row.grade, angle, near, -(row.score or 0.0), row.decided, row.case)


@lru_cache(maxsize=16)
def cached_rows(engine: Engine, quarter_id: str, version: str | None) -> list[RulingRow]:
    """The rows of a quarter for one data version. A load or a job writes a new version (suva.db.load.upsert). No row
    field depends on the decisions of the experts: the client applies them."""
    return Repository(engine).build_rows(quarter_id)


@lru_cache(maxsize=16)
def cached_legal_rules(engine: Engine, quarter_id: str, version: str | None) -> list[LegalRule]:
    """The legal rules of a quarter for one data version (as cached_rows)."""
    return Repository(engine).build_legal_rules(quarter_id)


@lru_cache(maxsize=2)
def cached_trends(engine: Engine, version: str | None) -> TrendsOutput:
    """The trends for one data version (as cached_rows)."""
    return Repository(engine).build_trends_output()


@dataclass
class Repository:
    engine: Engine

    def rules(self) -> Rules:
        """The rules that the experts saved, else the rules of the pipeline."""
        with Session(self.engine) as session:
            saved = session.get(schema.RuleSettings, 1)
        if saved is None:
            return Rules()
        features = saved.features or {}  # a JSON null is no saved points
        points = {name: float(features.get(name, default)) for name, default in FEATURE_POINTS.items()}
        return Rules(features=points, cut_off=saved.cut_off, review_from=saved.review_from, saved=True)

    def quarter_ids(self) -> list[str]:
        """The quarters in the app, newest first ("2026-Q2")."""
        with Session(self.engine) as session:
            quarters = session.scalars(select(schema.Assessment.quarter).distinct()).all()
        return sorted((q.replace(" ", "-") for q in quarters), reverse=True)

    def case_of(self, ruling_id: str) -> str | None:
        case = case_of_id(ruling_id)
        with Session(self.engine) as session:
            return session.scalar(select(schema.Ruling.case).where(schema.Ruling.case == case))

    def quarter_output(self, quarter_id: str) -> QuarterOutput:
        rows = self.rows(quarter_id)
        rules = self.rules()
        counts = GradeCounts(
            grade_4=sum(row.grade == 4 for row in rows),
            grade_3=sum(row.grade == 3 for row in rows),
            grade_2=sum(row.grade == 2 for row in rows),
            grade_1=sum(row.grade == 1 for row in rows),
        )
        return QuarterOutput(
            id=quarter_id,
            label=quarter_id.replace("-", " "),
            rulings=len(rows),
            counts=counts,
            cut_off=rules.cut_off,
            score_scale=1.0 + AGENT_WEIGHT,
        )

    def rows(self, quarter_id: str) -> list[RulingRow]:
        """Every ruling of the quarter in the order of list_order, from the cache of the current data version."""
        return cached_rows(self.engine, quarter_id, self.data_version())

    def data_version(self) -> str | None:
        with Session(self.engine) as session:
            return session.scalar(select(schema.DataVersion.version))

    def build_rows(self, quarter_id: str) -> list[RulingRow]:
        quarter = quarter_id.replace("-", " ")
        rules = self.rules()
        query = (
            select(
                schema.Ruling,
                schema.Assessment.score,
                schema.Assessment.payload["relevance"].as_float(),
                schema.TriageCheck.payload,
                schema.Submission.rank,
                schema.Extraction.novelty,
                schema.Extraction.changed,
                schema.MovementCheck.departs,
                schema.MovementCheck.holdings,
                schema.Summary.case,
                schema.Gist.payload["suva_angle"].astext,
                schema.Extraction.payload["contribution"]["summary"].astext,
            )
            .outerjoin(schema.Assessment, schema.Assessment.case == schema.Ruling.case)
            .outerjoin(schema.TriageCheck, schema.TriageCheck.case == schema.Ruling.case)
            .outerjoin(schema.Submission, schema.Submission.case == schema.Ruling.case)
            .outerjoin(schema.Extraction, schema.Extraction.case == schema.Ruling.case)
            .outerjoin(schema.MovementCheck, schema.MovementCheck.case == schema.Ruling.case)
            .outerjoin(schema.Summary, schema.Summary.case == schema.Ruling.case)
            .outerjoin(schema.Gist, schema.Gist.case == schema.Ruling.case)
            .where(schema.Ruling.quarter == quarter)
            .options(load_only(*LIST_COLUMNS, raiseload=True))
        )
        with Session(self.engine) as session:
            result = session.execute(query).all()
        rows = [
            self.row(
                ruling,
                Outputs(
                    score=score,
                    relevance=relevance,
                    triage=TriageOutput.model_validate(check) if check else None,
                    rank=rank,
                    novelty=novelty,
                    changed=bool(changed),
                    departs=departs,
                    movement=None if holdings is None else [HoldingVerdict.model_validate(h) for h in holdings],
                    summarised=summary is not None,
                    near=ruling.near,
                    angle=angle,
                    contribution=contribution,
                ),
                rules,
            )
            for (
                ruling,
                score,
                relevance,
                check,
                rank,
                novelty,
                changed,
                departs,
                holdings,
                summary,
                angle,
                contribution,
            ) in result
        ]
        return sorted(rows, key=list_order)

    def row(self, ruling: schema.Ruling, outputs: Outputs, rules: Rules) -> RulingRow:
        view = pipeline_view(ruling)
        graded = self.grade(view, outputs, rules)
        signals = self.case_law(ruling, outputs.novelty, outputs.movement)
        # model_validate checks the closed sets (language, outcome) that the database keeps as text.
        return RulingRow.model_validate(
            {
                "case": ruling.case,
                "id": case_id(ruling.case),
                "decided": ruling.decided.isoformat(),
                "published": ruling.published,
                "language": ruling.language,
                "chamber": ruling.case.split("_")[0],
                "area": ruling.area.replace("*", "").strip(),
                "subject": short_subject(ruling),
                "outcome": ruling.outcome,
                "bench": bench(view),
                "branch": branch(view),
                "suva_party": ruling.suva_party,
                "bge_planned": "*" in ruling.area,
                "simplified": ruling.simplified,
                "grade": graded.grade,
                "basis": graded.basis,
                "reason": graded.reason,
                "rule": graded.rule,
                "baseline": round(baseline_score(view, rules.features), 2),
                "score": graded.score,
                "rank": outputs.rank,
                "triage": outputs.triage.decision if outputs.triage else None,
                "near": outputs.near,
                "angle": outputs.angle,
                "assessed": outputs.score is not None,
                "summarised": outputs.summarised,
                "novelty": outputs.novelty,
                # The movement check, when it ran, is the better source: it compares with earlier case law.
                "case_law_changed": outputs.departs if outputs.departs is not None else outputs.changed,
                "bger_url": ruling.bger_url,
                "ecli": ecli(ruling.case, ruling.decided.isoformat()),
                "topic": ruling.topic,
                "signals": signals,
                "alert": any(signal.kind in ALERT for signal in signals),
                "laws_cited": ruling.laws_cited,
                "contribution": outputs.contribution,
            }
        )

    @staticmethod
    def case_law(ruling: schema.Ruling, novelty: str | None, movement: list[HoldingVerdict] | None) -> list[Signal]:
        """The signals of a ruling. Only a ruling of accident or invalidity insurance carries a signal."""
        if not is_candidate(pipeline_view(ruling)):
            return []
        wording = [Signal.model_validate(signal) for signal in ruling.signals]
        return signals_of(wording, ruling.area, novelty, movement)

    @staticmethod
    def grade(ruling: dict, outputs: Outputs, rules: Rules) -> Graded:
        """The grade of a ruling from the pipeline and the rules:

        | Grade | Condition |
        | --- | --- |
        | 4 | an include rule, or a score from the cut-off that the triage harness keeps |
        | 3 | a score from the cut-off that the triage harness leaves out or is unsure about |
        | 2 | a score from the review threshold to the cut-off; or excluded with a gist angle or near Suva's areas |
        | 1 | all other rulings |

        With saved feature points, the score is the new baseline plus the weighted relevance of the scorer.
        """
        rule = decide(ruling)
        name = rule.name if rule else None
        score = outputs.score
        if score is not None and outputs.relevance is not None and rules.features != FEATURE_POINTS:
            score = shortlist_score(ruling, outputs.relevance, rules.features)
        score = None if score is None else round(score, 2)
        if rule is not None and rule.decision == "exclude":
            reason: Reason = ruling["outcome"] if rule.name == "no_merits" else RULE_REASON[rule.name]
            score = None
        elif score is None:  # a candidate that the scorer did not score (one of its examples)
            reason = "not_scored"
        elif rule is not None:
            return Graded(4, "include_rule", None, name, score)
        elif is_shortlisted(score, rules.cut_off):
            kept = outputs.triage is not None and outputs.triage.decision == "keep"
            return (
                Graded(4, "triage_keep", None, None, score) if kept else Graded(3, "triage_not_kept", None, None, score)
            )
        elif score >= rules.review_from:
            return Graded(2, "review_band", None, None, score)
        else:
            reason = "low_score"
        if outputs.angle in ANGLE_ORDER:
            return Graded(2, "gist_angle", reason, name, score)
        if outputs.near:
            return Graded(2, "near", reason, name, score)
        return Graded(1, "far", reason, name, score)

    def mentioning(self, word: str) -> set[str]:
        """The rulings whose text or Knowledge objects hold the word (any case)."""
        pattern = "%" + word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        with Session(self.engine) as session:
            in_text = session.scalars(select(schema.Ruling.case).where(schema.Ruling.text.ilike(pattern))).all()
            in_knowledge = session.scalars(
                select(schema.Extraction.case).where(cast(schema.Extraction.payload, String).ilike(pattern))
            ).all()
        return set(in_text) | set(in_knowledge)

    def whys(self) -> dict[str, Why]:
        """The legal reason for the grade of each ruling that has one (suva.why)."""
        with Session(self.engine) as session:
            rows = session.scalars(select(schema.Why)).all()
        return {row.case: Why(why_de=row.why_de, why_fr=row.why_fr) for row in rows}

    def detail(self, ruling_id: str) -> RulingDetail | None:
        case = case_of_id(ruling_id)
        with Session(self.engine) as session:
            ruling = session.get(schema.Ruling, case)
            if ruling is None:
                return None
            assessment = session.get(schema.Assessment, case)
            check = session.get(schema.TriageCheck, case)
            movement = session.get(schema.MovementCheck, case)
            extraction = session.get(schema.Extraction, case)
            summary = session.get(schema.Summary, case)
            gist = session.get(schema.Gist, case)
            why = session.get(schema.Why, case)
            rank = session.get(schema.Submission, case)
            triage = TriageOutput.model_validate(check.payload) if check else None
            rules = self.rules()
            verdicts = [HoldingVerdict.model_validate(h) for h in movement.holdings] if movement else None
            outputs = Outputs(
                score=assessment.score if assessment else None,
                relevance=assessment.payload.get("relevance") if assessment else None,
                triage=triage,
                rank=rank.rank if rank else None,
                novelty=extraction.novelty if extraction else None,
                changed=extraction.changed if extraction else False,
                departs=movement.departs if movement else None,
                movement=verdicts,
                summarised=summary is not None,
                near=ruling.near,
                angle=gist.payload["suva_angle"] if gist and gist.payload else None,
                contribution=extraction.payload["contribution"]["summary"] if extraction else None,
            )
            paragraphs = paragraphs_of(ruling)
            row = self.row(ruling, outputs, rules)
            known = knowledge(paragraphs, extraction.payload) if extraction else None
            return RulingDetail(
                **row.model_dump(),
                chamber_name=ruling.chamber_name,
                lower_court=ruling.lower_court,
                parties=ruling.parties,
                judges=ruling.judges,
                operative_part=ruling.operative_part,
                precedents_cited=ruling.precedents_cited,
                features=[
                    Feature(name=f.name, points=f.points, met=f.met)
                    for f in baseline_features(pipeline_view(ruling), rules.features)
                ],
                assessment=Assessment.model_validate(assessment.payload) if assessment else None,
                check=triage,
                movement=verdicts or [],
                knowledge=known,
                summary=Summary(text_de=summary.text_de, text_fr=summary.text_fr) if summary else None,
                gist=Gist.model_validate(gist.payload) if gist and gist.payload else None,
                why=Why(why_de=why.why_de, why_fr=why.why_fr) if why else None,
                paragraphs=paragraphs,
            )

    def legal_rules(self, quarter_id: str) -> list[LegalRule]:
        """The rules of law that the rulings of the quarter state, the newest ruling first, from the cache of the
        current data version."""
        return cached_legal_rules(self.engine, quarter_id, self.data_version())

    def build_legal_rules(self, quarter_id: str) -> list[LegalRule]:
        query = (
            select(schema.Ruling, schema.Extraction.payload)
            .join(schema.Extraction, schema.Extraction.case == schema.Ruling.case)
            .where(schema.Ruling.quarter == quarter_id.replace("-", " "))
        )
        with Session(self.engine) as session:
            result = session.execute(query).all()
        rules = []
        for ruling, payload in result:
            found = knowledge(paragraphs_of(ruling), payload)
            rules += [
                LegalRule(
                    **claim.model_dump(),
                    case=ruling.case,
                    decided=ruling.decided.isoformat(),
                    transferability=found.transferability,
                )
                for claim in found.claims
                if claim.kind == ClaimKind.RULE_OF_LAW
            ]
        return sorted(rules, key=lambda rule: (rule.decided, rule.case), reverse=True)

    def rule_measures(self) -> tuple[list[QuarterMeasure], ExclusionCheck, list[BranchShare]]:
        """The rules on the labelled quarters: recall, precision and F2 of the accepted rulings (grade 3 or 4), the rulings that
        a rule excludes, and the share of each branch that Suva kept. A quarter is labelled when Suva's list of it is
        complete: its other rulings are labelled not relevant. The query reads no ruling text."""
        columns = [
            schema.Ruling.case,
            schema.Ruling.quarter,
            schema.Ruling.label,
            schema.Ruling.area,
            schema.Ruling.outcome,
            schema.Ruling.judges,
            schema.Ruling.suva_party,
            schema.Ruling.laws_cited,
            schema.Assessment.score,
            schema.Assessment.payload["relevance"].as_float().label("relevance"),
        ]
        rules = self.rules()
        with Session(self.engine) as session:
            labelled = select(schema.Ruling.quarter).where(schema.Ruling.label == "not_relevant").distinct()
            query = (
                select(*columns)
                .outerjoin(schema.Assessment, schema.Assessment.case == schema.Ruling.case)
                .where(schema.Ruling.quarter.in_(labelled))
            )
            rulings = session.execute(query).mappings().all()
        quarters = sorted({r["quarter"] for r in rulings})
        measures = []
        for quarter in quarters:
            scored = [r for r in rulings if r["quarter"] == quarter and r["case"] not in EXAMPLE_OUTPUTS]
            relevant = {r["case"] for r in scored if r["label"] == "relevant"}
            selected = {
                r["case"]
                for r in scored
                if self.grade(dict(r), Outputs(score=r["score"], relevance=r["relevance"]), rules).grade >= 3
            }
            found = len(relevant & selected)
            recall = found / len(relevant) if relevant else 0.0
            precision = found / len(selected) if selected else 0.0
            measures.append(
                QuarterMeasure(
                    quarter=quarter,
                    relevant=len(relevant),
                    selected=len(selected),
                    found=found,
                    recall=round(recall, 3),
                    precision=round(precision, 3),
                    f2=round(f_beta(precision, recall), 3),
                )
            )
        decided = [(r, decide(dict(r))) for r in rulings]
        excluded = [r for r, rule in decided if rule and rule.decision == "exclude"]
        merits = [r for r, rule in decided if not (rule and rule.decision == "exclude")]
        branches = [
            BranchShare(
                branch=name,
                rulings=sum(branch(dict(r)) == name for r in merits),
                kept=sum(branch(dict(r)) == name and r["label"] == "relevant" for r in merits),
            )
            for name in get_args(Branch)
        ]
        exclusions = ExclusionCheck(
            quarters=quarters, excluded=len(excluded), relevant=sum(r["label"] == "relevant" for r in excluded)
        )
        return measures, exclusions, branches

    def law_watch(self, today: date) -> LawWatchOutput:
        """The watched acts in force, their changes of the last two years and what is coming (suva.lawwatch)."""
        version = schema.LawVersion
        articles = select(func.count()).select_from(func.jsonb_object_keys(version.articles)).scalar_subquery()
        with Session(self.engine) as session:
            versions = session.execute(
                select(
                    version.act, version.version, version.title_de, version.title_fr, articles.label("articles")
                ).order_by(version.version)
            ).all()
            changes = session.scalars(
                select(schema.LawChange)
                .where(schema.LawChange.version > today - timedelta(days=lawwatch.HISTORY_DAYS))
                .order_by(schema.LawChange.version.desc(), schema.LawChange.id)
            ).all()
            business = session.scalars(select(schema.ParliamentItem).order_by(schema.ParliamentItem.submitted.desc()))
            upcoming = [self.business_item(item) for item in business]
            checked = session.scalar(select(func.max(schema.LawCheck.at)))
        in_force = {
            v.act: ActInForce(act=v.act, version=v.version, articles=v.articles, **self.fedlex_urls(v.act, v.version))
            for v in versions
            if v.version <= today
        }
        adopted = [
            UpcomingItem(
                id=f"fedlex:{v.act}:{v.version}",
                kind="fedlex",
                number=None,
                title_de=v.title_de,
                title_fr=v.title_fr,
                date=v.version,
                status_de=None,
                status_fr=None,
                acts=[v.act],
                articles=list(dict.fromkeys(c.article for c in changes if (c.act, c.version) == (v.act, v.version))),
                **self.fedlex_urls(v.act, v.version),
            )
            for v in versions
            if v.version > today
        ]
        recent = [
            LawChange.model_validate(
                {key: getattr(c, key) for key in LawChange.model_fields if hasattr(c, key)}
                | {"in_force": c.version, **self.fedlex_urls(c.act, c.version, c.article)}
            )
            for c in changes
            if c.version <= today
        ]
        acts = [in_force[act] for act in lawwatch.WATCHED_ACTS if act in in_force]
        return LawWatchOutput(in_force=acts, recent_changes=recent, upcoming=adopted + upcoming, checked=checked)

    @staticmethod
    def fedlex_urls(act: str, version: date, article: str | None = None) -> dict[str, str]:
        return {f"url_{language}": lawwatch.fedlex_url(act, version, language, article) for language in ("de", "fr")}

    @staticmethod
    def business_item(item: schema.ParliamentItem) -> UpcomingItem:
        return UpcomingItem.model_validate(
            {key: getattr(item, key) for key in UpcomingItem.model_fields if hasattr(item, key)}
            | {
                "id": f"parliament:{item.id}",
                "date": item.submitted,
                "articles": [],
                "url_de": lawwatch.business_url(item.id, "de"),
                "url_fr": lawwatch.business_url(item.id, "fr"),
            }
        )

    def reconciliation(self, quarter_id: str) -> list[DayCheck]:
        """Each bger.ch daily list that names rulings of the quarter: how many it lists and which ones are missing.
        bger.ch publishes a ruling days to months after its decision, so the lists of a quarter run past its end."""
        quarter = quarter_id.replace("-", " ")
        with Session(self.engine) as session:
            loaded = set(session.scalars(select(schema.Ruling.case).where(schema.Ruling.quarter == quarter)))
            listed = session.execute(select(schema.Publication)).scalars().all()
        by_day: defaultdict[str, list[str]] = defaultdict(list)
        for publication in listed:
            if quarter_of(publication.decided) == quarter:
                by_day[publication.published.isoformat()].append(publication.case)
        days = []
        for day, cases in sorted(by_day.items()):
            missing = sorted(case for case in cases if case not in loaded)
            days.append(DayCheck(day=day, listed=len(cases), found=len(cases) - len(missing), missing=missing))
        return days

    def trends(self) -> TrendsOutput:
        """The trends over every ruling in the database (suva.trends), from the cache of the current data version."""
        return cached_trends(self.engine, self.data_version())

    def build_trends_output(self) -> TrendsOutput:
        """The query reads no ruling text."""
        columns = [
            schema.Ruling.quarter,
            schema.Ruling.decided,
            schema.Ruling.area,
            schema.Ruling.suva_party,
            schema.Ruling.laws_cited,
            schema.Ruling.outcome,
            schema.Ruling.parties,
            schema.Ruling.lower_court,
            schema.Ruling.topic,
            schema.Ruling.evidence_weighed,
            schema.Ruling.evidence_rejected,
        ]
        with Session(self.engine) as session:
            result = session.execute(select(*columns)).mappings().all()
        rulings = [dict(row) | {"decided": row["decided"].isoformat()} for row in result]
        return TrendsOutput.model_validate(build_trends(rulings).model_dump())


def paragraphs_of(ruling: schema.Ruling) -> list[Paragraph]:
    return [
        Paragraph(id=p.id, section=p.section.value, reference=p.reference, text=p.text)
        for p in split_ruling(ruling.text)
    ]


def knowledge(paragraphs: list[Paragraph], extraction: dict) -> Knowledge:
    """The Knowledge objects of a ruling: each claim with its consideration and its checked quotes."""
    by_id = {p.id: p for p in paragraphs}
    contribution = extraction["contribution"]
    principal = set(contribution["principal"])
    claims = []
    for claim in extraction["claims"]:
        rule = claim["rule"] or {}
        quotes = [
            Quote(
                paragraph=quote["paragraph"],
                reference=by_id[quote["paragraph"]].reference if quote["paragraph"] in by_id else "",
                text=quote["text"],
                verified=quote["paragraph"] in by_id and quote["text"] in by_id[quote["paragraph"]].text,
            )
            for quote in claim["quotes"]
        ]
        claims.append(
            Claim(
                id=claim["id"],
                kind=claim["kind"],
                text=claim["text"],
                quotes=quotes,
                principal=claim["id"] in principal,
                status=rule.get("status"),
                scope=rule.get("scope"),
                force=rule.get("force"),
                norms=rule.get("norms", []),
                concepts=rule.get("concepts", []),
                precedents=[Precedent.model_validate(p) for p in rule.get("precedents", [])],
            )
        )
    return Knowledge(
        claims=claims,
        gaps=extraction["gaps"],
        contribution=contribution["summary"],
        novelty=contribution["novelty"],
        transferability=contribution["transferability"],
    )

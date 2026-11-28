"""Rule recall: which statements of law in Suva's summary the extraction holds as claims.

DETAILS >>>
Two steps keep the measure stable across extraction versions. First, each Suva summary is split into its statements
of law once; the split depends only on the summary, so the agent cache returns the same reference for every version.
Second, each statement is matched against the extracted claims, with the ruling's paragraphs at hand: a statement
that the ruling does not contain is Suva's own commentary and does not count as a miss.

Usage: python -m suva.knowledge.judge data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/knowledge/recall.jsonl
"""

import asyncio
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, Field

from suva.agent import Agent
from suva.knowledge.models import ParagraphInput
from suva.knowledge.source import Section, split_ruling

SPLIT_INSTRUCTIONS: Final = """\
A Suva lawyer wrote this summary of a Swiss Federal Supreme Court ruling. We use it as the reference for what a legal
expert keeps from the ruling. List its statements of law: general legal statements that hold beyond the case (a rule,
a test, a criterion, a definition, an allocation of proof, the general answer to a legal question, a point left
open). Ignore the facts of the case, the procedural history and the outcome. Give each statement once, as one
sentence in the language of the summary, keeping the summary's own words where possible. Split a sentence that
holds several statements.
"""

MATCH_INSTRUCTIONS: Final = """\
You check an automatic extraction of a Swiss Federal Supreme Court ruling against the statements of law that a Suva
lawyer kept in a summary of the same ruling. For each statement, find the extracted claims that express the same
legal content (same meaning, not same words; a claim may be narrower or broader only in wording, not in content):
- rule: a rule_of_law claim expresses it.
- application_only: only an application, finding or other claim expresses it, no rule_of_law claim.
- missing: the ruling contains it (give the paragraph IDs) but no claim expresses it.
- commentary: the ruling does not contain it; the lawyer added it (for example a remark on accident insurance).
"""


class SummaryStatements(BaseModel):
    statements: list[str]


class SummaryInput(BaseModel):
    case: str
    summary: str


class StatementMatch(BaseModel):
    statement: str
    match: Literal["rule", "application_only", "missing", "commentary"]
    claims: list[str] = Field(description="IDs of the claims that express it.")
    paragraphs: list[str] = Field(description="IDs of the ruling's paragraphs that contain it.")


class RecallJudgement(BaseModel):
    reason: str
    statements: list[StatementMatch]


class ExtractedClaim(BaseModel):
    id: str
    kind: str
    text: str


class MatchInput(BaseModel):
    case: str
    statements: list[str]
    claims: list[ExtractedClaim]
    paragraphs: list[ParagraphInput]


SPLIT: Final = Agent("judge-summary-statements", SPLIT_INSTRUCTIONS, SummaryStatements, judge=True)
MATCH: Final = Agent("judge-statement-match", MATCH_INSTRUCTIONS, RecallJudgement, judge=True)


def main() -> None:
    rulings_path, extractions, out = map(Path, sys.argv[1:4])
    rulings = {r["case"]: r for r in map(json.loads, rulings_path.open(encoding="utf-8"))}
    summaries = {s["case"]: s for s in json.loads(Path("docs/data-map.json").read_text(encoding="utf-8"))["summaries"]}
    rows = [row for row in map(json.loads, extractions.open(encoding="utf-8")) if row["case"] in summaries]
    cases = [row["case"] for row in rows]

    splits = asyncio.run(
        SPLIT.run_many(
            [SummaryInput(case=case, summary=summaries[case]["text_de"]) for case in cases],
            labels=cases,
            session="judge summary statements",
        )
    )
    inputs = [
        MatchInput(
            case=row["case"],
            statements=split.statements,
            claims=[ExtractedClaim(id=c["id"], kind=c["kind"], text=c["text"]) for c in row["claims"]],
            paragraphs=[
                ParagraphInput(id=p.id, section=p.section, reference=p.reference, text=p.text)
                for p in split_ruling(rulings[row["case"]]["text"])
                if p.section is not Section.HEADER
            ],
        )
        for row, split in zip(rows, splits, strict=True)
    ]
    judgements = asyncio.run(MATCH.run_many(inputs, labels=cases, session=f"judge statement match {extractions.stem}"))

    totals: Counter[str] = Counter()
    with out.open("w", encoding="utf-8") as handle:
        for given, judgement in zip(inputs, judgements, strict=True):
            handle.write(json.dumps({"case": given.case} | judgement.model_dump(), ensure_ascii=False) + "\n")
            totals.update(s.match for s in judgement.statements)
    in_ruling = sum(totals.values()) - totals["commentary"]
    print(f"{len(inputs)} rulings, statements: {dict(totals)}, rule recall {totals['rule'] / max(1, in_ruling):.0%}")


if __name__ == "__main__":
    main()

"""The "Why" of a grade in legal terms: the question that the ruling decides and what it means for Suva, in DE and FR.

DETAILS >>>
The grade comes from the app (suva.api.repository), so the run reads the graded rulings from the database
(`make db-load` first). One model call for each ruling of grade 2 to 4: from its Knowledge objects and assessment, or
from its gist when the pipeline excluded it. Grade 1 has a fixed sentence for its exclusion in the web app.

Usage: python -m suva.why data/whys --quarter "2026 Q2"
"""

import argparse
import asyncio
import json
from pathlib import Path
from typing import Final

from pydantic import BaseModel, Field

from suva.agent import Agent, load_env
from suva.api.models import Grade, Reason, RulingDetail
from suva.api.repository import Repository, case_id
from suva.db import engine

MAX_RULES: Final = 6


class WhyInput(BaseModel):
    case: str
    language: str
    area: str
    subject: str
    outcome: str
    grade: Grade
    exclusion: Reason | None = Field(description="Why the pipeline excluded the ruling, if it did.")
    decides: str = Field(description="What the ruling decides.")
    rules: list[str] = Field(description="The principal rules of law that the court states.")
    relevance: str | None = Field(description="The assessment of the relevance for Suva, in German.")
    triage: str | None = Field(description="The comparison with Suva's earlier decisions, in German.")


class WhyOutput(BaseModel):
    reason: str = Field(description="One sentence: the legal point that decides the grade.")
    why_de: str
    why_fr: str


INSTRUCTIONS: Final = """\
You explain to a lawyer of Suva, the largest Swiss accident insurer, why one ruling of the Swiss Federal Supreme
Court has its grade. Each Monday the lawyers review the new rulings in an app. Each ruling has one grade: 4 and 3
are accepted (Suva reads and summarises them), 2 is rejected but worth a look, 1 is rejected. The app shows your
text as the "Why" of the grade, above the rules of law and the summaries. The lawyer reads it to agree with the
grade or to change it.

Give the legal reason, not the method: the question of law that the ruling decides and why it matters, or does not
matter enough, for accident insurance (UVG/UVV) and for the general part of social insurance law (ATSG). For grade 4
or 3, say what the lawyer gains (a new or clarified rule, a correction of the practice of the insurers or the
cantonal courts, a frequent question decided). For grade 2, say why the ruling stays outside the list (settled case
law applied to individual facts, another branch of social insurance, a question of fact or of evidence in the
single case, no decision on the merits) and what can still be of interest. The input gives what the ruling decides
and the assessment of its relevance; use only the input.

Write about 40 words in German (why_de): one sentence on the question that the ruling decides, one sentence on why
it matters, or stays outside, for accident insurance. Write the same content in Swiss legal French (why_fr). Cite
acts by article ("Art. 6 UVG", "art. 6 LAA"). Do not repeat the subject line. Never name a score, a threshold, a triage, a
check, an agent or the pipeline: the lawyer does not need them.
"""

AGENT: Final = Agent("why-v1", INSTRUCTIONS, WhyOutput)


def why_input(detail: RulingDetail) -> WhyInput | None:
    """The input of a ruling of grade 2 to 4, from its gist or its Knowledge objects; None for the others."""
    if detail.grade < 2:
        return None
    if detail.gist:
        decides, rules, relevance = detail.gist.question, [detail.gist.holding], detail.gist.suva_note
    elif detail.knowledge:
        decides, relevance = detail.knowledge.contribution, detail.assessment.explanation if detail.assessment else None
        rules = [c.text for c in detail.knowledge.claims if c.kind == "rule_of_law" and c.principal][:MAX_RULES]
    else:
        return None
    return WhyInput(
        case=detail.case,
        language=detail.language,
        area=detail.area,
        subject=detail.subject,
        outcome=detail.outcome,
        grade=detail.grade,
        exclusion=detail.reason,
        decides=decides,
        rules=rules,
        relevance=relevance,
        triage=detail.check.explanation if detail.check else None,
    )


async def write_whys(inputs: list[WhyInput], concurrency: int) -> list[dict]:
    """One row for each ruling: the case and the Why. A call that the endpoint blocks (content filter) gives no row,
    and the app says that the Why is pending."""
    gate = asyncio.Semaphore(concurrency)

    async def one(given: WhyInput) -> dict | None:
        async with gate:
            try:
                output = await AGENT.run(given, label=given.case)
            except Exception:  # the content filter of the endpoint
                return None
        return {"case": given.case} | output.model_dump()

    return [row for row in await asyncio.gather(*(one(given) for given in inputs)) if row]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("out", type=Path, help="Folder; writes <quarter>.jsonl")
    parser.add_argument("--quarter", required=True)
    parser.add_argument("--cases", nargs="*", help="Only these cases (a sample)")
    parser.add_argument("--concurrency", type=int, default=32)
    args = parser.parse_args()
    load_env()
    repository = Repository(engine())
    quarter_id = args.quarter.replace(" ", "-")
    cases = [row.case for row in repository.rows(quarter_id) if not args.cases or row.case in args.cases]
    details = (repository.detail(case_id(case)) for case in cases)
    inputs = [given for detail in details if detail and (given := why_input(detail))]
    rows = asyncio.run(write_whys(inputs, args.concurrency))
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"{quarter_id}.jsonl"
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(f"{len(rows)} whys in {path}: {len(inputs) - len(rows)} blocked")


if __name__ == "__main__":
    main()

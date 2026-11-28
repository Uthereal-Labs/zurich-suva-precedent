"""Gist of a ruling that the pipeline excludes: what the case is about and what the court held, in 30 seconds.

DETAILS >>>
The pipeline writes Knowledge objects and summaries only for candidates. An expert can overrule an exclusion, so
the excluded rulings that are near Suva's areas get a gist: one model call on a bounded extract of the text (the
facts, each consideration shortened, the paragraph that states the disputed question in full, the operative part).
Near (no model): an insurance area, a cited social-insurance or insurance act, or "Unfall", "accident", "Suva" or
"CNA" in the text. The holding quote is checked word for word against the text; the app shows the check. A call
that the endpoint blocks (content filter) is recorded with `blocked`, and the ruling keeps the data without model.
A "direct" angle of the model stays direct only for the social-insurance divisions (8 and 9) and for a criminal
ruling (divisions 6 and 7) that cites the ATSG; for any other division it becomes "indirect" (no model).

Usage: python -m suva.gist data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/gists --quarter "2026 Q2"
"""

import argparse
import asyncio
import json
import re
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, Field

from suva.agent import Agent, load_env
from suva.knowledge.source import Section, split_ruling
from suva.shortlist import bench, decide

MAX_FACTS: Final = 1500
MAX_PARAGRAPH: Final = 600
MAX_QUESTION: Final = 1500
MAX_TOTAL: Final = 14_000
QUESTION_RE: Final = re.compile(r"streitig|zu prüfen|litigieux|est de savoir|controvers|oggetto del litigio", re.I)
NEAR_ACTS: Final = frozenset({"ATSG", "UVG", "UVV", "IVG", "KVG", "AVIG", "AHVG", "BVG", "ELG", "MVG", "VVG", "EOG"})
NEAR_AREA_RE: Final = re.compile(r"versicherung|assurance|assicurazion|haftpflicht|responsabilit", re.I)
NEAR_TEXT_RE: Final = re.compile(r"\bUnfall|\baccident|\binfortun|\bSuva\b|\bCNA\b|\bINSAI\b")
SOCIAL_DIVISION_RE: Final = re.compile(r"[89]\D")
CRIMINAL_DIVISION_RE: Final = re.compile(r"[67]\D")

Angle = Literal["none", "indirect", "direct"]


def near(ruling: dict) -> bool:
    """A ruling near Suva's areas, without a model (see the module docstring)."""
    return bool(
        NEAR_AREA_RE.search(ruling["area"])
        or NEAR_ACTS & set(ruling["laws_cited"])
        or NEAR_TEXT_RE.search(ruling["text"])
    )


class GistParagraph(BaseModel):
    reference: str
    text: str


class GistInput(BaseModel):
    case: str
    language: str
    area: str
    subject: str
    lower_court: str
    parties: str
    bench: int
    outcome: str
    exclusion: str | None = Field(description="The rule that excluded the ruling, if any.")
    laws_cited: list[str]
    paragraphs: list[GistParagraph]
    operative_part: str


class GistOutput(BaseModel):
    reason: str = Field(description="Two sentences at most: the decisive question and the angle for Suva.")
    gist_de: str
    gist_fr: str
    question: str
    holding: str
    holding_quote: str
    holding_reference: str
    suva_angle: Angle
    suva_note: str


INSTRUCTIONS: Final = """\
You write the gist of one ruling of the Swiss Federal Supreme Court for Suva, the largest Swiss accident insurer.
Suva's lawyers review every ruling of a quarter (about 2,000). A pipeline excludes most of them by rules (another
area of law, no decision on the merits, a single judge) or by a low score, and keeps a few dozen. A lawyer can
overrule the pipeline and mark an excluded ruling relevant. Your gist lets the lawyer understand the ruling in
30 seconds and decide whether to open it. The app shows it next to the subject, the parties, the outcome and the
operative part, so do not repeat them in other words: say what the case is about and what the court held.

The input holds the header data, the exclusion rule (if any), and an extract of the ruling: the facts, the
considerations (shortened) and the operative part, each paragraph with its reference (E. 4.1). Use only the input.
- gist_de and gist_fr: two or three sentences each, in German and in French: the dispute, the decisive holding with
  its consideration "(E. 4.2)" / "(consid. 4.2)", and the outcome. Name parties by their role in this case (der
  Beschwerdeführer, die Versicherte, le prévenu, l'assureur), never by the placeholder (A.________); a person is
  "der Versicherte" only in an insurance case. Do not describe acts of violence or injuries in more detail than the
  legal question needs.
- question: the legal question that the court decides, one sentence, in the language of the ruling.
- holding: the decisive answer of the court in general terms, one sentence, in the language of the ruling. When the
  court does not decide on the merits, say why (time limit, no reasons, withdrawal).
- holding_quote: the words of the court that carry the holding (not the operative part), copied exactly (one
  sentence or a part of it); holding_reference: the reference of that paragraph.
- suva_angle: the safety net of the exclusion rules. The app flags each "direct" ruling for the lawyer to open
  first, so "direct" must be a ruling that a Suva lawyer would really read and could cite in an accident-insurance
  case. Ask: does the holding itself decide a question of accident insurance (UVG/UVV), or does it state, clarify or
  limit a rule of the ATSG general part or of the procedure before the social insurers and the cantonal insurance
  courts that an accident insurer applies the same way (evidence value of medical reports, income comparison,
  revision and reconsideration, restitution and its time limits, restoration of a time limit, notification,
  objection and appeal, legal aid)? Then the angle is direct, also when the ruling comes from another branch of
  social insurance. A ruling of criminal law is direct only when it decides the rights of a social insurer in the
  proceedings. The angle is at most indirect when the ruling only applies the own law of another branch (AHV
  contributions, ALV benefits and short-time work, IV-specific rules, health insurance tariffs and residual financing
  of care, supplementary benefits, occupational pensions), when it decides only the procedure before the Federal
  Supreme Court (BGG: its time limits, the advance on costs, restoration of its time limits, interim decisions), or
  when it only rejects an appeal for lack of reasons. indirect: the ruling touches accident insurance at the edge
  (a private daily allowance or accident insurance under the VVG and the proof of incapacity for work, liability
  after an accident, regress of an insurer, coordination of insurers, an accident or an incapacity for work as a
  decisive fact). A ruling of another branch is indirect only when it touches accident insurance in one of these
  ways. none: otherwise. suva_note: one German sentence that says why.
"""

AGENT: Final = Agent("gist-v2", INSTRUCTIONS, GistOutput)


def gist_input(ruling: dict) -> GistInput:
    """The header data and a bounded extract of the text: the facts, then every consideration shortened."""
    paragraphs = split_ruling(ruling["text"])
    extract, used = [], 0
    for p in paragraphs:
        if p.section is Section.FACTS and used < MAX_FACTS:
            text = p.text[: MAX_FACTS - used]
            extract.append(GistParagraph(reference=p.reference, text=text))
            used += len(text)
    for p in paragraphs:
        if p.section is not Section.CONSIDERATIONS or used >= MAX_TOTAL:
            continue
        cap = MAX_QUESTION if QUESTION_RE.search(p.text[:300]) else MAX_PARAGRAPH
        text = p.text if len(p.text) <= cap else p.text[:cap] + " […]"
        extract.append(GistParagraph(reference=p.reference, text=text))
        used += len(text)
    rule = decide(ruling)
    return GistInput(
        case=ruling["case"],
        language=ruling["language"],
        area=ruling["area"],
        subject=ruling["subject"],
        lower_court=ruling["lower_court"],
        parties=ruling["parties"][:400],
        bench=bench(ruling),
        outcome=ruling["outcome"],
        exclusion=rule.reason if rule and rule.decision == "exclude" else None,
        laws_cited=sorted(ruling["laws_cited"], key=lambda law: -ruling["laws_cited"][law])[:8],
        paragraphs=extract,
        operative_part=ruling["operative_part"][:1500],
    )


def division_angle(ruling: dict, angle: Angle) -> Angle:
    """The angle after the division rule: "direct" only in a social division or a criminal ruling with the ATSG."""
    chamber = ruling["case"].split("_")[0]
    social = SOCIAL_DIVISION_RE.fullmatch(chamber)
    criminal = CRIMINAL_DIVISION_RE.fullmatch(chamber) and "ATSG" in ruling["laws_cited"]
    return "indirect" if angle == "direct" and not (social or criminal) else angle


def verified(quote: str, text: str) -> bool:
    """The quote is a part of the text, apart from spaces, quotation marks and case."""

    def plain(value: str) -> str:
        return re.sub(r"\s+", " ", value.replace("«", '"').replace("»", '"')).strip().lower()

    return len(quote) > 10 and plain(quote).rstrip(".") in plain(text)


async def write_gists(rulings: list[dict], concurrency: int) -> list[dict]:
    """One row per ruling: the gist with its quote check, or `blocked` when the endpoint refused the call."""
    gate = asyncio.Semaphore(concurrency)

    async def one(ruling: dict) -> dict:
        async with gate:
            try:
                output = await AGENT.run(gist_input(ruling), label=ruling["case"])
            except Exception as error:  # the content filter of the endpoint; the ruling keeps its data
                return {"case": ruling["case"], "blocked": type(error).__name__}
        return (
            {"case": ruling["case"]}
            | output.model_dump()
            | {"suva_angle": division_angle(ruling, output.suva_angle)}
            | {"verified": verified(output.holding_quote, ruling["text"])}
        )

    return await asyncio.gather(*(one(ruling) for ruling in rulings))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("rulings", type=Path)
    parser.add_argument("extractions", type=Path)
    parser.add_argument("out", type=Path, help="Folder; writes <quarter>.jsonl")
    parser.add_argument("--quarter", required=True)
    parser.add_argument("--concurrency", type=int, default=32)
    args = parser.parse_args()
    load_env()
    with_objects = {json.loads(line)["case"] for line in args.extractions.open(encoding="utf-8")}
    rulings = [
        ruling
        for ruling in map(json.loads, args.rulings.open(encoding="utf-8"))
        if ruling["quarter"] == args.quarter and ruling["case"] not in with_objects and near(ruling)
    ]
    rows = asyncio.run(write_gists(rulings, args.concurrency))
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"{args.quarter.replace(' ', '-')}.jsonl"
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    blocked = sum("blocked" in row for row in rows)
    checked = sum(row.get("verified", False) for row in rows)
    print(f"{len(rows)} gists in {path}: {blocked} blocked, {checked} quotes verified")


if __name__ == "__main__":
    main()

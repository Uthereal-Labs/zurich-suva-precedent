"""Relations of a history ruling: its principal holdings and how each relates to the precedents it cites.

DETAILS >>>
The case-law graph needs, for every ruling since 2020, what it held and how it stands to earlier case law (cites,
confirms, specifies, departs). The full Knowledge-object extraction (suva.knowledge) costs about one cent per ruling
and runs on the current candidates; for the history one agent call per ruling reads the considerations and returns
the principal holdings only, with the same Status, and each precedent link with the words that cite it. Only rulings decided on the merits by a bench
are read. Cost: about 0.15 cents per ruling on the development model.

Usage: python -m suva.graph.relations data/history/rulings.jsonl data/graph/relations.jsonl [--sample 50]
"""

import argparse
import asyncio
import json
import random
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, Field

from suva.agent import Agent
from suva.knowledge.models import Status
from suva.knowledge.source import Section, split_ruling
from suva.shortlist import NO_MERITS, bench

MAX_CHARS: Final = 60_000

INSTRUCTIONS: Final = """\
You read the considerations of a Swiss Federal Supreme Court ruling in social insurance law and record what the
ruling holds and how it stands to earlier case law. The records build a history graph of case law: for a new ruling,
a later step looks up the earlier holdings on the same norm and concept to judge whether the new ruling restates,
refines or departs from them. Suva, the Swiss accident insurer, uses this to find the rulings that move case law.

Record the principal holdings: the rules of law that decide the legal questions of the ruling, in general terms and
in the language of the ruling, at most six. Leave out admissibility, the standard of review, costs and the plain
appraisal of the evidence of this case. For each holding:
- reference: the consideration that states it (E. 4.2; consid. 4.2).
- status: restated (settled case law), specified (makes settled case law more precise or decides an open point),
  new (interprets a provision for the first time), changed (departs from case law; "Praxisänderung", "changement
  de jurisprudence").
- norms: the provisions in German abbreviation ("Art. 6 Abs. 2 UVG", "Art. 17 Abs. 1 ATSG").
- concepts: the legal concepts in German ("Rentenrevision", "adäquater Kausalzusammenhang").
- precedents: each ruling or leading case that the court cites for this holding. Judge the relation of each
  citation on its own, from the sentence that cites it, not from the status of the holding:
  - confirms: cited in support ("vgl.", "mit Hinweisen", "selon la jurisprudence"). This is the usual case.
  - specifies: the court says that it makes this precedent more precise, limits or extends it ("präzisiert",
    "in Präzisierung von", "en précisant", "il convient de préciser").
  - departs: the court says that it does not follow this precedent any more ("Änderung der Rechtsprechung",
    "an … nicht festgehalten", "entgegen", "changement de jurisprudence", "s'écarter de").
  - cites: only mentioned, for something else than the holding.
  quote: up to 25 words copied from the sentence that cites the precedent.
"""


class RelationsInput(BaseModel):
    case: str
    decided: str
    language: str
    subject: str
    considerations: list[str]  # "E. 4.2: <text>"


class Link(BaseModel):
    citation: str = Field(description="As cited, for example 'BGE 141 V 9 E. 2.3' or '8C_123/2024'.")
    relation: Literal["cites", "confirms", "specifies", "departs"]
    quote: str


class Holding(BaseModel):
    reference: str
    text: str
    status: Status
    norms: list[str]
    concepts: list[str]
    precedents: list[Link]


class RelationsOutput(BaseModel):
    holdings: list[Holding] = Field(description="The principal holdings, at most six.")


AGENT: Final = Agent("relations-v2", INSTRUCTIONS, RelationsOutput)


def relations_input(ruling: dict) -> RelationsInput:
    paragraphs = [p for p in split_ruling(ruling["text"]) if p.section is Section.CONSIDERATIONS]
    considerations, size = [], 0
    for paragraph in paragraphs:
        line = f"{paragraph.reference}: {paragraph.text}"
        if size + len(line) > MAX_CHARS:
            break
        considerations.append(line)
        size += len(line)
    return RelationsInput(
        case=ruling["case"],
        decided=ruling["decided"],
        language=ruling["language"],
        subject=ruling["subject"],
        considerations=considerations,
    )


def readable(ruling: dict) -> bool:
    """Decided on the merits by a bench: the rulings with holdings worth recording."""
    return ruling["outcome"] not in NO_MERITS and bench(ruling) >= 3


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("rulings", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--sample", type=int, help="Read a random sample (for the hand check).")
    parser.add_argument("--concurrency", type=int, default=128)
    args = parser.parse_args()
    rulings = [r for r in map(json.loads, args.rulings.open(encoding="utf-8")) if readable(r)]
    if args.sample:
        rulings = random.Random(7).sample(rulings, args.sample)
    inputs = [relations_input(r) for r in rulings]
    cases = [r["case"] for r in rulings]
    outputs = asyncio.run(
        AGENT.run_many(inputs, labels=cases, session=f"{AGENT.name} {len(cases)}", concurrency=args.concurrency)
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as out:
        for case, output in zip(cases, outputs, strict=True):
            out.write(json.dumps({"case": case} | output.model_dump(mode="json"), ensure_ascii=False) + "\n")
    holdings = sum(len(o.holdings) for o in outputs)
    links = sum(len(h.precedents) for o in outputs for h in o.holdings)
    print(f"{len(outputs)} rulings: {holdings} holdings, {links} precedent links → {args.out}")


if __name__ == "__main__":
    main()

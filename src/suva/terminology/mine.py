"""Suva's house terms: German and French term pairs mined from Suva's own summaries.

DETAILS >>>
Each Suva summary exists in German and in French, written separately by the same lawyer. An agent lists the pairs of
terms that name the same thing in both texts. A pair is kept only when the German term occurs in the German text and
the French term in the French text (case-insensitive), so no pair comes from the model alone. Pairs are merged
across summaries with their count and cases. For experiments, --quarters limits the source summaries, so the
held-out summaries of 2026 Q1 do not leak into the term base.

Usage: python -m suva.terminology.mine data/terminology/suva-terms.jsonl [--quarters "2025 Q3" "2025 Q4"]
"""

import argparse
import asyncio
import json
from collections import defaultdict
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, Field

from suva.agent import Agent
from suva.terminology.acts import normalize

INSTRUCTIONS: Final = """\
A Suva lawyer wrote two summaries of the same Swiss Federal Supreme Court ruling: one in German and one in French.
The French text is not a translation; the lawyer uses the terms that French-speaking lawyers use. We build Suva's
terminology from these pairs, so that our own summaries use Suva's words in each language.

List every pair of terms that name the same thing in both texts: legal concepts (Integritätsentschädigung /
indemnité pour atteinte à l'intégrité), institutions and roles (Suva / CNA, IV-Stelle / office AI, versicherte Person
/ personne assurée), courts (Vorinstanz / premiers juges, kantonales Gericht / tribunal cantonal), norms and their
abbreviations (Art. 6 Abs. 2 UVG / art. 6 al. 2 LAA), and the set phrases of the summaries (Das Bundesgericht
erinnert daran / Le Tribunal fédéral rappelle). Copy each term exactly as it stands in its text, in its base form
where the text allows it. Leave out words that are the same in both languages and pairs whose meaning differs.
"""


class SummaryPair(BaseModel):
    case: str
    text_de: str
    text_fr: str


class TermPair(BaseModel):
    de: str
    fr: str
    kind: Literal["concept", "institution", "court", "norm", "phrase"]


class TermPairs(BaseModel):
    pairs: list[TermPair] = Field(description="Every pair, each term copied from its text.")


class HouseTerm(BaseModel):
    """A merged term pair of Suva's summaries."""

    de: str
    fr: str
    kind: str
    count: int
    cases: list[str]


MINER: Final = Agent("terms-mine-v1", INSTRUCTIONS, TermPairs)


def verified(pair: TermPair, summary: SummaryPair) -> bool:
    """The German term is in the German text and the French term in the French text."""
    return normalize(pair.de) in normalize(summary.text_de) and normalize(pair.fr) in normalize(summary.text_fr)


def merge(found: list[tuple[str, TermPair]]) -> list[HouseTerm]:
    """One house term per (de, fr), most frequent first."""
    groups: dict[tuple[str, str], list[tuple[str, TermPair]]] = defaultdict(list)
    for case, pair in found:
        groups[normalize(pair.de), normalize(pair.fr)].append((case, pair))
    terms = [
        HouseTerm(
            de=items[0][1].de,
            fr=items[0][1].fr,
            kind=items[0][1].kind,
            count=len(items),
            cases=sorted({c for c, _ in items}),
        )
        for items in groups.values()
    ]
    return sorted(terms, key=lambda t: (-t.count, t.de.lower()))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("out", type=Path)
    parser.add_argument("--quarters", nargs="*", default=[])
    args = parser.parse_args()
    summaries = json.loads(Path("docs/data-map.json").read_text(encoding="utf-8"))["summaries"]
    pairs = [
        SummaryPair(case=s["case"], text_de=s["text_de"].strip(), text_fr=s["text_fr"].strip())
        for s in summaries
        if not args.quarters or s["quarter"] in args.quarters
    ]
    outputs = asyncio.run(MINER.run_many(pairs, labels=[p.case for p in pairs], session=f"{MINER.name} {len(pairs)}"))
    found = [(summary.case, pair) for summary, output in zip(pairs, outputs, strict=True) for pair in output.pairs]
    kept = [(case, pair) for case, pair in found if verified(pair, next(p for p in pairs if p.case == case))]
    terms = merge(kept)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as out:
        out.writelines(term.model_dump_json() + "\n" for term in terms)
    print(f"{len(pairs)} summaries: {len(found)} pairs, {len(kept)} verified, {len(terms)} house terms in {args.out}")


if __name__ == "__main__":
    main()

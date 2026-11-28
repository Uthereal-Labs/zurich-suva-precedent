"""Aligned terms: the German and French term of each legal concept that a ruling's Knowledge objects name.

DETAILS >>>
The concepts of a rule are written in the language of the ruling (German, French or Italian), and Suva's house terms
cover only a part of them. A harness (suva.harness) finds the German and the French term
of each concept with the term-base tools (suva.terminology.server): it proposes a term, checks it against the law
text and the court's rulings, and tries another form when the check fails. A one-shot agent guessed the wording,
and half of its terms were not in use. The final gate stays deterministic: a term is kept only when it is in use:
it occurs in the official text of a cited article in its language, or in at least MIN_RULINGS rulings of the
corpus in its language. So the base holds the terms that the law and the court use, never a free translation.

Usage: python -m suva.terminology.align data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/terminology \
       --cases … [--shortlist data/shortlist/2026-Q2.jsonl --top 10]
"""

import argparse
import asyncio
import json
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel

from suva.harness import Harness
from suva.terminology.acts import normalize, parse_norm
from suva.terminology.laws import LawSide

MIN_RULINGS: Final = 3
MAX_CONCEPTS: Final = 20
MIN_TERM_CHARS: Final = 3

INSTRUCTIONS: Final = """\
You find the German and the French legal term for each concept of a Swiss Federal Supreme Court ruling. Suva, the
Swiss accident insurer, writes its summaries in both languages with the terms that German-speaking and
French-speaking lawyers use; a writer agent uses your terms for that. Each concept comes with a claim of the ruling
that names it and the official text of the articles that the claim cites.

Find the wording in use; do not translate word for word. For each concept:
1. search_house_terms: when Suva's summaries already pair the concept, take Suva's terms.
2. Otherwise propose the German and the French term and check each one: search_law finds the wording of the
   official law text and gives the same paragraph in the other language; search_rulings shows how many rulings of
   the court use a phrase in that language. A term is in use when the law text has it or at least three rulings do.
3. When a check finds nothing, try the shorter or the usual form (a noun phrase without articles, the core concept
   of a long phrase) and check again. Keep a concept out of the answer when no form is in use.
When the concept is already in German or French, keep it as the term of that language when it is in use.
"""


class ConceptContext(BaseModel):
    concept: str
    claim: str
    articles: list[str]  # "Art. 6 Abs. 2 UVG: <German text> || art. 6 al. 2 LAA: <French text>"


class AlignInput(BaseModel):
    case: str
    language: str
    concepts: list[ConceptContext]


class ConceptTerms(BaseModel):
    concept: str
    de: str
    fr: str


class AlignOutput(BaseModel):
    terms: list[ConceptTerms]


class AlignedTerm(BaseModel):
    """A concept with its German and French term and the evidence that each term is in use."""

    concept: str
    de: str
    fr: str
    evidence_de: Literal["law", "rulings"]
    evidence_fr: Literal["law", "rulings"]
    cases: list[str]


HARNESS: Final = Harness("terms-v1", INSTRUCTIONS, AlignOutput, servers={"terminology": "suva.terminology.server"})


def align_input(ruling: dict, extraction: dict, laws: dict[tuple[str, str], dict]) -> AlignInput:
    """Each concept of the ruling's rules, with the first claim that names it and that claim's cited articles."""
    contexts: dict[str, ConceptContext] = {}
    for claim in extraction["claims"]:
        if not claim["rule"]:
            continue
        articles = []
        for norm in claim["rule"]["norms"]:
            ref = parse_norm(norm)
            if ref and (law := laws.get((ref.act, ref.article))):
                de, fr = LawSide.model_validate(law["de"]).cited(ref), LawSide.model_validate(law["fr"]).cited(ref)
                articles.append(f"{ref.cite('de')}: {de} || {ref.cite('fr')}: {fr}")
        for concept in claim["rule"]["concepts"]:
            contexts.setdefault(concept, ConceptContext(concept=concept, claim=claim["text"], articles=articles))
    return AlignInput(case=ruling["case"], language=ruling["language"], concepts=list(contexts.values()))


class Usage:
    """Where a term is in use: the official article text or the court's rulings, per language."""

    def __init__(self, rulings: list[dict], laws: list[dict]) -> None:
        self.rulings = {
            language: [normalize(r["text"]) for r in rulings if r["language"] == language] for language in ("de", "fr")
        }
        self.laws = {
            language: normalize(" ".join(" ".join(law[language]["paragraphs"].values()) for law in laws))
            for language in ("de", "fr")
        }

    def evidence(self, term: str, language: str, context: ConceptContext) -> Literal["law", "rulings"] | None:
        needle = normalize(term).strip()
        if len(needle) < MIN_TERM_CHARS:  # an empty or tiny term occurs in every text
            return None
        if needle in normalize(" ".join(context.articles)) or needle in self.laws[language]:
            return "law"
        found = 0
        for text in self.rulings[language]:
            found += needle in text
            if found >= MIN_RULINGS:
                return "rulings"
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("rulings", type=Path)
    parser.add_argument("extractions", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cases", nargs="*", default=[])
    parser.add_argument("--shortlist", type=Path, help="Also align the top rulings of a shortlist (suva.relevance).")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--concurrency", type=int, default=8)
    args = parser.parse_args()

    rulings = {r["case"]: r for r in map(json.loads, args.rulings.open(encoding="utf-8"))}
    extractions = {e["case"]: e for e in map(json.loads, args.extractions.open(encoding="utf-8"))}
    law_rows = [json.loads(line) for line in (args.out / "laws.jsonl").open(encoding="utf-8")]
    laws = {(law["act"], law["article"]): law for law in law_rows}
    cases = list(args.cases)
    if args.shortlist:
        top = args.shortlist.read_text(encoding="utf-8").strip().split(", ")[: args.top]
        cases += [case for case in top if case not in cases]
    # One run per batch of concepts: a run over 50 concepts made hundreds of tool calls and hit the time limit.
    inputs = [
        given.model_copy(update={"concepts": given.concepts[start : start + MAX_CONCEPTS]})
        for given in (align_input(rulings[case], extractions[case], laws) for case in cases)
        for start in range(0, len(given.concepts), MAX_CONCEPTS)
    ]
    labels = [given.case for given in inputs]
    outputs = asyncio.run(HARNESS.run_many(inputs, labels=labels, concurrency=args.concurrency, skip_failures=True))

    usage = Usage(list(rulings.values()), law_rows)
    aligned: dict[tuple[str, str], AlignedTerm] = {}
    rejected = 0
    for given, output in zip(inputs, outputs, strict=True):
        if output is None:
            continue
        contexts = {c.concept: c for c in given.concepts}
        for term in output.terms:
            context = contexts.get(term.concept)
            if context is None:
                continue
            evidence_de, evidence_fr = usage.evidence(term.de, "de", context), usage.evidence(term.fr, "fr", context)
            if evidence_de is None or evidence_fr is None:
                rejected += 1
                continue
            key = term.de.lower(), term.fr.lower()
            if key in aligned:
                aligned[key].cases.append(given.case)
            else:
                aligned[key] = AlignedTerm(
                    concept=term.concept,
                    de=term.de,
                    fr=term.fr,
                    evidence_de=evidence_de,
                    evidence_fr=evidence_fr,
                    cases=[given.case],
                )
    with (args.out / "aligned-terms.jsonl").open("w", encoding="utf-8") as out:
        out.writelines(term.model_dump_json() + "\n" for term in aligned.values())
    print(f"{len(cases)} rulings: {len(aligned)} aligned terms, {rejected} rejected (not in use)")


if __name__ == "__main__":
    main()

"""Extraction v2: a staged pipeline turns a ruling into its Knowledge objects.

DETAILS >>>
Stage 1 reads one consideration at a time (E. 4 with E. 4.1, 4.2, …, and the operative part) and gives every
paragraph its disposition and every claim it holds. Small inputs let the model cover every paragraph, so statements
of law and general holdings inside application or evidence paragraphs are not lost (v1, one call per ruling, missed
about a third of the statements in Suva's summaries). Stage 2 reads all claims of the ruling and adds the
relationships, the contribution and the gaps. Claim IDs are renumbered across considerations; every quote is then
grounded in its paragraph (suva.knowledge.grounding).

Usage: python -m suva.knowledge.extract data/rulings/rulings.jsonl data/knowledge/extractions.jsonl --cases 8C_313/2024 …
       python -m suva.knowledge.extract … --set eval   (the rulings with a Suva summary, plus a sample without)
       python -m suva.knowledge.extract … --set candidates --concurrency 32   (all candidates, suva.candidates)
"""

import argparse
import asyncio
import json
import random
from dataclasses import asdict
from itertools import groupby
from pathlib import Path
from typing import Final

from suva.agent import Agent
from suva.candidates import is_candidate
from suva.knowledge.grounding import ground
from suva.knowledge.models import (
    ClaimSummary,
    ConsiderationInput,
    ConsiderationOutput,
    Extraction,
    ParagraphInput,
    SynthesisInput,
    SynthesisOutput,
)
from suva.knowledge.source import Paragraph, Section, split_ruling

PURPOSE: Final = """\
Why: Suva, the largest Swiss accident insurer, must know every new ruling of the Swiss Federal Supreme Court that
changes how it handles claims. Its lawyers read the rulings of each quarter, keep the relevant ones and write a short
summary of each. A shortlist agent navigates the Knowledge objects that you build to decide which rulings are
relevant and why, and a writer builds the summaries from them. Suva's summaries keep the statements of law and the
court's general holdings (with the consideration, for example "E. 4.3.2"), a little of the facts and the outcome.
They drop admissibility, the standard of review, the appraisal of evidence specific to the case and the costs.
"""

CONSIDERATION_INSTRUCTIONS: Final = f"""\
You read one consideration of a ruling (or its operative part) and turn it into Knowledge objects.

{PURPOSE}
Dispositions. Give every input paragraph exactly one disposition:
- law: states, interprets or restates the law in general terms ("Gemäss Art. 17 Abs. 1 ATSG …",
  "Rechtsprechungsgemäss …", "Selon la jurisprudence …").
- question: states what is in dispute ("Streitig und zu prüfen ist …", "Est litigieux …").
- application: applies the law to the facts of this case.
- evidence_appraisal: weighs medical reports, expert opinions or other evidence.
- procedure: admissibility, standard of review, simplified procedure, costs, legal aid, operative orders.
- facts: facts of this case.

Claims. Go through every paragraph, sentence by sentence; completeness matters more than brevity. Write each
assertion of the court as one self-contained sentence in the language of the ruling, with at least one exact quote
(copy the wording character by character from the paragraph you cite):
- legal_question: each question the court answers here, and each question it expressly leaves open ("kann
  offenbleiben", "offen gelassen", "peut rester indécise", "può rimanere aperta"): write that it stays open.
- rule_of_law: every statement that holds beyond this case, from any paragraph:
  1. Statements of the law in general terms (mostly law paragraphs). Also restated settled case law.
  2. Holdings: what the court says while applying the law or weighing evidence that holds for other cases too
     ("eine grosse Geschwindigkeitsdifferenz allein lässt keinen Schluss auf die Unfallkräfte zu", "dass der
     behandelnde Arzt vom Gutachten abweicht, rechtfertigt allein keine weiteren Beweismassnahmen", "eine
     Bearbeitungsdauer von drei Arbeitstagen ist nicht aussergewöhnlich", "die Auslegung des Begriffs der
     Hilflosigkeit ist eine Rechtsfrage"). Write the holding in general terms, without the parties.
  One rule_of_law for each statement: when the court lists several criteria, conditions or tests, give each its
  own rule_of_law. Give its meaning:
  - force: requirement, permission, prohibition, definition, test (a criterion or method), burden (of proof).
  - status: restated (settled case law, usually with a BGE citation or "rechtsprechungsgemäss"); specified (the
    court makes settled law more precise or decides an open point; a holding of this ruling is specified unless it
    is new or changed); new (the court interprets a provision for the first time); changed (the court departs
    from its case law, "Praxisänderung").
  - norms: provisions in German abbreviation ("Art. 22 Abs. 2 lit. c UVV", "Art. 17 Abs. 1 ATSG").
  - concepts: the legal concepts in German ("Rentenrevision", "Verwertbarkeit der Restarbeitsfähigkeit").
  - scope: accident (UVG/UVV), general_part (ATSG rules that apply to all social insurance branches, also accident
    insurance), branch_specific (only invalidity, old-age, unemployment, …), procedure (BGG, court procedure).
  - precedents: cited rulings and how the rule relates to them.
- application: the rule applied to this case; one claim per question decided here.
- finding: a finding of fact or an appraisal of evidence that decides the case.
- procedural: admissibility, simplified procedure (Art. 109 BGG), decision by a single judge, costs.
- outcome: the decision on the appeal (operative part).
Number the claims c1, c2, … in reading order. Boilerplate paragraphs (standard of review, costs) need a
disposition but no claim, unless they hold a holding.
"""

SYNTHESIS_INSTRUCTIONS: Final = f"""\
You receive all claims extracted from one ruling, consideration by consideration, and connect them.

{PURPOSE}
Relationships: rule_of_law answers legal_question; application applies rule_of_law; finding supports application;
rule_of_law refines rule_of_law (a criterion of a general rule, or a more precise statement); rule_of_law
departs_from a rule it overrules. Use only the given claim IDs.

Contribution: what this ruling adds to case law. principal lists the rule_of_law claims, holdings first, that a
lawyer must know from this ruling (a holding on a recurring question counts, even when it rests on settled law;
leave out boilerplate rules on procedure and standard of review). novelty is the highest status of the principal
rules. transferability says whether the contribution binds accident insurance: direct (UVG/UVV), general_part (an
ATSG concept shared with accident insurance), indirect (invalidity or another branch, relevant to accident
insurance only through coordination, for example the assessment of the degree of invalidity), none.

Gaps: only content of legal weight that the claims miss, if the claims show it (for example a legal question
without any rule that answers it).
"""

CONSIDERATION: Final = Agent("extract-v2-consideration", CONSIDERATION_INSTRUCTIONS, ConsiderationOutput)
SYNTHESIS: Final = Agent("extract-v2-synthesis", SYNTHESIS_INSTRUCTIONS, SynthesisOutput)


def considerations(ruling: dict) -> list[ConsiderationInput]:
    """One input per top-level consideration (E. 1, E. 2, …) and one for the operative part."""
    paragraphs = [p for p in split_ruling(ruling["text"]) if p.section in (Section.CONSIDERATIONS, Section.OPERATIVE)]

    def group(paragraph: Paragraph) -> str:
        if paragraph.section is Section.OPERATIVE:
            return "Dispositiv"
        return f"E. {paragraph.number.split('.')[0]}" if paragraph.number else "E."

    return [
        ConsiderationInput(
            case=ruling["case"],
            language=ruling["language"],
            subject=ruling["subject"],
            lower_court=ruling["lower_court"],
            consideration=name,
            paragraphs=[ParagraphInput(id=p.id, section=p.section, reference=p.reference, text=p.text) for p in group_],
        )
        for name, group_ in ((name, list(items)) for name, items in groupby(paragraphs, key=group))
    ]


def assemble(parts: list[ConsiderationOutput], synthesis: SynthesisOutput) -> Extraction:
    claims = [claim for part in parts for claim in part.claims]
    return Extraction(
        reason=synthesis.reason,
        dispositions=[d for part in parts for d in part.dispositions],
        claims=claims,
        relationships=synthesis.relationships,
        contribution=synthesis.contribution,
        gaps=synthesis.gaps,
    )


def renumber(parts: list[ConsiderationOutput]) -> list[ConsiderationOutput]:
    """Give the claims of all considerations one sequence of IDs (c1, c2, …) in reading order."""
    counter = 0
    renumbered = []
    for part in parts:
        claims = []
        for claim in part.claims:
            counter += 1
            claims.append(claim.model_copy(update={"id": f"c{counter}"}))
        renumbered.append(part.model_copy(update={"claims": claims}))
    return renumbered


async def extract_many(rulings: list[dict], concurrency: int) -> list[Extraction]:
    inputs = [considerations(ruling) for ruling in rulings]
    flat = [item for items in inputs for item in items]
    labels = [f"{item.case} {item.consideration}" for item in flat]
    outputs = iter(
        await CONSIDERATION.run_many(
            flat, labels=labels, session=f"{CONSIDERATION.name} {len(rulings)} rulings", concurrency=concurrency
        )
    )
    parts = [renumber([next(outputs) for _ in items]) for items in inputs]
    by_id = [{p.id: p for p in split_ruling(ruling["text"])} for ruling in rulings]
    syntheses = await SYNTHESIS.run_many(
        [
            SynthesisInput(
                case=ruling["case"],
                language=ruling["language"],
                subject=ruling["subject"],
                claims=[
                    ClaimSummary(
                        id=claim.id,
                        kind=claim.kind,
                        reference=next(
                            (paragraphs[q.paragraph].reference for q in claim.quotes if q.paragraph in paragraphs), ""
                        ),
                        text=claim.text,
                        status=claim.rule.status if claim.rule else None,
                        scope=claim.rule.scope if claim.rule else None,
                    )
                    for part in ruling_parts
                    for claim in part.claims
                ],
            )
            for ruling, ruling_parts, paragraphs in zip(rulings, parts, by_id, strict=True)
        ],
        labels=[ruling["case"] for ruling in rulings],
        session=f"{SYNTHESIS.name} {len(rulings)} rulings",
        concurrency=concurrency,
    )
    return [assemble(p, s) for p, s in zip(parts, syntheses, strict=True)]


async def extraction_rows(rulings: list[dict], concurrency: int) -> list[dict]:
    """The grounded Knowledge objects of the rulings, as rows of data/knowledge/extractions.jsonl."""
    extractions = await extract_many(rulings, concurrency)
    rows = []
    for ruling, extraction in zip(rulings, extractions, strict=True):
        grounded, report = ground(extraction, split_ruling(ruling["text"]))
        rows.append({"case": ruling["case"]} | grounded.model_dump(mode="json") | {"grounding": asdict(report)})
    return rows


def eval_cases(rulings: dict[str, dict], summarised: set[str], negatives: int, seed: int = 7) -> list[str]:
    """The rulings with a Suva summary, plus not-relevant rulings decided on the merits by a bench."""
    pool = sorted(
        case
        for case, r in rulings.items()
        if r["label"] == "not_relevant"
        and r["outcome"] not in ("not_entered", "struck_off")
        and ("Unfall" in r["area"] or "Invalid" in r["area"] or "accident" in r["area"] or "invalidit" in r["area"])
    )
    return sorted(summarised & rulings.keys()) + random.Random(seed).sample(pool, negatives)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("rulings", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cases", nargs="*", default=[])
    parser.add_argument("--set", choices=["eval", "candidates"], default=None)
    parser.add_argument("--negatives", type=int, default=10)
    parser.add_argument("--concurrency", type=int, default=8)
    args = parser.parse_args()

    rulings = {r["case"]: r for r in map(json.loads, args.rulings.open(encoding="utf-8"))}
    cases = list(args.cases)
    if args.set == "eval":
        summary_map = json.loads(Path("docs/data-map.json").read_text(encoding="utf-8"))
        cases += eval_cases(rulings, {s["case"] for s in summary_map["summaries"]}, args.negatives)
    if args.set == "candidates":
        cases += sorted(case for case, r in rulings.items() if is_candidate(r))
    rows = asyncio.run(extraction_rows([rulings[case] for case in cases], args.concurrency))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as out:
        out.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    print(f"{len(rows)} extractions in {args.out}")


if __name__ == "__main__":
    main()

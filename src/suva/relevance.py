"""Relevance scorer: an agent reads a ruling dossier and judges its relevance for Suva, with an explanation.

DETAILS >>>
The examples come from 2025 Q4 (Suva's labels and summaries) and stay out of the dev quarter 2026 Q1, on which the
scorer is measured (suva.shortlist: recall, precision, F2 against the feature baseline). The relevance is the
probability that Suva's lawyers keep the ruling; recall matters more than precision.

The shortlist score adds the feature baseline and half the relevance (0 when the baseline excludes the ruling). The
baseline carries the strong prior of the branch (about 3 in 4 accident rulings are kept, 1 in 8 invalidity rulings);
the agent ranks the rulings inside a branch. Together they beat each part on both labelled quarters. CUT_OFF and the
prompt's rates come from these quarters, so neither is a held-out estimate.

CUT_OFF is below the cut-off with the best F2 (0.50: F2 0.81 on 2025 Q4 without the examples, 0.73 on 2026 Q1),
because Suva weighs recall first. An invalidity ruling needs a relevance of 0.70 at 0.50 and of 0.60 at 0.45, and
three relevant rulings have 0.60 to 0.68. At 0.45 the recall is 96 % and 94 % (from 88 % and 90 %) and F2 is 0.79 and
0.70. The added rulings score below the others, so the relevant rulings in the top 10 and the top 30 of the submission
stay the same.

Usage: python -m suva.relevance data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/shortlist --quarter "2026 Q1"
"""

import argparse
import asyncio
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, Field

from suva.agent import Agent
from suva.candidates import is_candidate
from suva.dossier import RulingDossier, build_dossier
from suva.shortlist import FEATURE_POINTS, INCLUDED, FeatureName, baseline_score, decide, evaluate

INSTRUCTIONS: Final = """\
You decide whether a new ruling of the Swiss Federal Supreme Court is relevant for Suva, the largest Swiss accident
insurer. Suva's lawyers read all rulings of a quarter and keep the ones that matter for handling accident insurance
claims; they write a summary of each. Your judgement builds their shortlist. Missing a relevant ruling is much worse
than proposing one too many: give a high relevance whenever the lawyers would plausibly keep the ruling.

The input is a dossier built from the ruling's Knowledge objects: branch, bench, procedure, whether the court decided
on the merits, the bger.ch star "planned for the official collection (BGE)", Suva as a party, the legal questions,
the contribution (what the ruling adds to case law, with its novelty and its transferability to accident insurance),
the principal rules, other holdings and restated rules, each with the consideration (E. 4.1), status and scope.

Suva's practice, measured on its lists of 2025 Q4 and 2026 Q1:
- Accident insurance (UVG/UVV), decided on the merits by a bench of three or five: most are kept (about 3 in 4).
  Kept: causation, adequacy and the psychological criteria, injuries similar to an accident (Art. 6 Abs. 2 UVG),
  insured earnings, integrity compensation, end of the medical treatment, evidence from Suva physicians and expert
  opinions, insurance coverage and subordination to Suva. Left out: rulings that only weigh the evidence of the case
  under settled law, often in the simplified procedure (Art. 109 BGG), with nothing a lawyer would reuse.
- Invalidity insurance (IVG), decided on the merits: few are kept (about 1 in 8). Kept when a holding or rule bears on
  questions that accident insurance decides the same way: the ATSG general part (revision under Art. 17 ATSG and its
  comparison base, assessment of the degree of invalidity and the income comparison, LSE wage tables and deductions,
  usability of the residual work capacity, helplessness, evidence value of expert reports and assessments, social
  wage, payment to third parties, delay of justice). Left out: routine pension cases that apply settled law to the
  facts and weigh the medical evidence, even when they restate the general rules.
- A star "planned for BGE" or a bench of five signals a ruling of principle: keep it when it touches accident or
  invalidity insurance.
- Never kept: no decision on the merits (not entered, struck off, decision by a single judge), and other areas of law
  unless the ruling turns on accident insurance.

relevance: the probability (0 to 1) that Suva keeps the ruling. decision: relevant from 0.5. topics: the legal
concepts that make it relevant or not, in German. explanation: two or three sentences in German for Suva's lawyers:
what the court held and why it matters (or does not matter) for accident insurance, with the considerations (E. …).
"""
AGENT_WEIGHT: Final = 0.5
CUT_OFF: Final = 0.45


class RelevanceAssessment(BaseModel):
    reason: str = Field(description="Scratchpad: the decisive holdings and how they bear on accident insurance.")
    relevance: float = Field(ge=0, le=1)
    decision: Literal["relevant", "not_relevant"]
    topics: list[str]
    explanation: str
    references: list[str] = Field(description="Considerations that carry the decision, for example 'E. 5.3'.")


EXAMPLE_OUTPUTS: Final = {
    "8C_177/2025": RelevanceAssessment(
        reason="Accident insurance on the merits, Suva party. Holding E. 4.1: when the medical reports do not settle "
        "whether a lesion is on the exhaustive list of Art. 6 Abs. 2 UVG, the insurer must order an independent "
        "expert opinion (Art. 44 ATSG) before deciding. Reusable for every listed-injury case.",
        relevance=0.9,
        decision="relevant",
        topics=["unfallähnliche Körperschädigung", "Art. 6 Abs. 2 UVG", "Abklärungspflicht", "Art. 44 ATSG"],
        explanation="Kann gestützt auf die medizinischen Berichte nicht entschieden werden, ob eine Verletzung unter "
        "die abschliessende Liste von Art. 6 Abs. 2 UVG fällt, muss der Unfallversicherer vor dem Entscheid ein "
        "Gutachten nach Art. 44 ATSG einholen (E. 4.1). Das betrifft die Abklärungspflicht der Suva bei jeder "
        "Listenverletzung.",
        references=["E. 4.1"],
    ),
    "8C_29/2025": RelevanceAssessment(
        reason="Accident insurance, but simplified procedure; the court applies the settled psycho-practice criteria "
        "of adequacy to this case. Only restated rules and a fact-bound assessment of one criterion.",
        relevance=0.2,
        decision="not_relevant",
        topics=["adäquater Kausalzusammenhang", "Psycho-Praxis"],
        explanation="Das Urteil wendet die gefestigten Adäquanzkriterien der Psycho-Praxis auf den Einzelfall an "
        "(E. 3.3, E. 4.2) und ergeht im vereinfachten Verfahren. Es enthält keine Aussage, die über den Fall hinaus "
        "für die Unfallversicherung neu oder präzisiert wäre.",
        references=["E. 3.3", "E. 4.2"],
    ),
    "8C_313/2024": RelevanceAssessment(
        reason="Invalidity insurance, but the holdings concern the revision under Art. 17 ATSG, which accident "
        "insurance pensions follow too: a final revision decision as new comparison base, no binding effect of an "
        "earlier work-capacity estimate once a revision ground exists (E. 5.3), and the physician's role versus the "
        "usability of the residual work capacity (E. 6).",
        relevance=0.75,
        decision="relevant",
        topics=["Rentenrevision", "Art. 17 ATSG", "Vergleichsbasis", "Verwertbarkeit der Restarbeitsfähigkeit"],
        explanation="Das Urteil präzisiert die Rentenrevision nach Art. 17 ATSG: Liegt ein Revisionsgrund vor, bindet "
        "eine frühere Schätzung der Arbeitsfähigkeit nicht, und das Gericht stellt die Arbeitsfähigkeit gestützt auf "
        "die gesamten Akten neu fest (E. 4.2, E. 5.3). Diese Grundsätze gelten auch für Renten der Unfallversicherung.",
        references=["E. 4.2", "E. 5.3", "E. 6.1"],
    ),
    "8C_103/2025": RelevanceAssessment(
        reason="Invalidity insurance, new application after a refusal. The court restates the settled revision rules "
        "and then weighs one psychiatric expert opinion; the only holding (E. 5.6) is bound to that opinion.",
        relevance=0.25,
        decision="not_relevant",
        topics=["Neuanmeldung", "Beweiswert eines Gutachtens"],
        explanation="Das Urteil wiederholt die gefestigte Rechtsprechung zur anspruchsrelevanten Änderung (E. 2.4) und "
        "würdigt im Übrigen ein einzelnes psychiatrisches Gutachten (E. 5). Es bringt für die Unfallversicherung keine "
        "verwertbare neue Aussage.",
        references=["E. 2.4", "E. 5.6"],
    ),
    "9C_382/2025": RelevanceAssessment(
        reason="Invalidity insurance, but the question is the invalidity income and social wage in a family business: "
        "the income comparison is the same in accident insurance, and the new Art. 25 Abs. 1 IVV raises the question "
        "of how accident insurance treats social wage.",
        relevance=0.7,
        decision="relevant",
        topics=["Invalideneinkommen", "Soziallohn", "Einkommensvergleich", "Familienbetrieb"],
        explanation="Ein über den branchenüblichen Ansätzen liegender Lohn im Familienbetrieb gilt erst dann als "
        "Invalideneinkommen, wenn die angepassten Einsatzmöglichkeiten ausgeschöpft sind und der Lohn durch eine "
        "gleichwertige Arbeitsleistung gedeckt ist (E. 3.2, E. 5.3.2). Das betrifft den Einkommensvergleich auch in "
        "der Unfallversicherung.",
        references=["E. 3.2", "E. 5.3.2"],
    ),
    "8C_403/2025": RelevanceAssessment(
        reason="Not entered by a single judge because the advance on costs was not paid. No decision on the merits.",
        relevance=0.02,
        decision="not_relevant",
        topics=["Nichteintreten", "Kostenvorschuss"],
        explanation="Die Einzelrichterin trat auf die Beschwerde nicht ein, weil der Kostenvorschuss nicht geleistet "
        "wurde. Das Urteil enthält keinen Entscheid in der Sache.",
        references=[],
    ),
}


def scorer(examples: list[tuple[RulingDossier, RelevanceAssessment]]) -> Agent[RulingDossier, RelevanceAssessment]:
    return Agent("relevance-v1", INSTRUCTIONS, RelevanceAssessment, examples=examples)


def shortlist_score(ruling: dict, relevance: float, points: Mapping[FeatureName, float] = FEATURE_POINTS) -> float:
    """The rules decide first (suva.shortlist.RULES); else the baseline plus the weighted relevance."""
    if rule := decide(ruling):
        return INCLUDED + AGENT_WEIGHT * relevance if rule.decision == "include" else 0.0
    return baseline_score(ruling, points) + AGENT_WEIGHT * relevance


def is_shortlisted(score: float, cut_off: float = CUT_OFF) -> bool:
    """Whether the score reaches the cut-off (the experts can save another one), on the two decimals that the app
    shows.

    As a float, 0.15 + 0.5 * 0.6 is 0.44999999999999996. Without the rounding, an invalidity ruling with a relevance
    of 0.6 stays below the cut-off.
    """
    return round(score, 2) >= cut_off


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("rulings", type=Path)
    parser.add_argument("extractions", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--quarter", default="2026 Q1")
    parser.add_argument("--concurrency", type=int, default=64)
    args = parser.parse_args()

    rulings = {r["case"]: r for r in map(json.loads, args.rulings.open(encoding="utf-8"))}
    extractions = {e["case"]: e for e in map(json.loads, args.extractions.open(encoding="utf-8"))}
    examples = [(build_dossier(rulings[case], extractions[case]), output) for case, output in EXAMPLE_OUTPUTS.items()]
    cases = sorted(
        case
        for case, r in rulings.items()
        if r["quarter"] == args.quarter and is_candidate(r) and case not in EXAMPLE_OUTPUTS
    )
    dossiers = [build_dossier(rulings[case], extractions[case]) for case in cases]
    agent = scorer(examples)
    session = f"{agent.name} {args.quarter}"
    assessments = asyncio.run(agent.run_many(dossiers, labels=cases, session=session, concurrency=args.concurrency))

    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"{args.quarter.replace(' ', '-')}.jsonl"
    with path.open("w", encoding="utf-8") as out:
        for case, assessment in zip(cases, assessments, strict=True):
            score = shortlist_score(rulings[case], assessment.relevance)
            row = {"case": case, "score": score, "shortlisted": is_shortlisted(score)} | assessment.model_dump()
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    # The examples are not scored: they stay out of the evaluation.
    scores = {case: 0.0 for case, r in rulings.items() if r["quarter"] == args.quarter and case not in EXAMPLE_OUTPUTS}
    scores |= {case: shortlist_score(rulings[case], a.relevance) for case, a in zip(cases, assessments, strict=True)}
    # The submission format of the challenge: shortlisted cases, best score first, separated by commas. `make triage`
    # then puts the rulings that the triage harness keeps first.
    shortlisted = sorted((case for case, score in scores.items() if is_shortlisted(score)), key=lambda c: -scores[c])
    path.with_suffix(".txt").write_text(", ".join(shortlisted) + "\n", encoding="utf-8")
    relevant = {case for case in scores if rulings[case]["label"] == "relevant"}
    if relevant:
        results = evaluate(scores, relevant)
        at_cut_off = min((r for r in results if is_shortlisted(r.threshold)), key=lambda r: r.threshold)
        for result in [*results[:3], at_cut_off]:
            print(
                f"cut-off {result.threshold:.2f}: {result.selected} selected, recall {result.recall:.0%}, "
                f"precision {result.precision:.0%}, F2 {result.f2:.2f}, missed {result.missed}"
            )
    print(f"{len(assessments)} assessments in {path}")


if __name__ == "__main__":
    main()

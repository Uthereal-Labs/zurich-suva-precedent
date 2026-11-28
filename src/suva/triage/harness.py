"""Triage harness: one decision per candidate ruling (keep or leave out for Suva), with the criterion and the reasons.

DETAILS >>>
The relevance scorer (suva.relevance) gives a probability, and one cut-off must fit every branch; the model is not
calibrated for that. Here the rules decide first (suva.shortlist.RULES), and an FX harness decides each remaining
candidate like a lawyer: it reads the dossier, looks up the case law (suva.graph.server) and Suva's earlier
decisions on similar rulings (suva.triage.server, only earlier quarters), and names the criterion of Suva's practice
that decides. "unsure" counts as keep: recall matters more than precision.

Measured (R / P / F2): 2026 Q1 81 % / 56 % / 0.74 against the score's 90 % / 41 % / 0.73 at its best cut-off (0.50);
2025 Q4 80 % / 71 % / 0.78 against 88 % / 63 % / 0.81 (its memory has only kept rulings of 2025 Q3). Without Suva's
decisions the recall falls to 24-35 %; without a default per branch (accident keep, invalidity leave out) to 48-55 %.
No mix with the score raises F2 on both quarters: about 10 of 21 false positives in Q1 have a near-identical ruling
that Suva kept, so the labels set the ceiling. The submitted list stays the score's (suva.relevance.CUT_OFF); the
harness splits it into a core tier (shortlisted and kept by the harness: Q1 R 81 % / P 58 %, Q4 R 80 % / P 74 %) and
a review tier with reasons, and the submission lists the core tier first: relevant in the top 30 rise from 17 to 19
(Q1) and 20 to 21 (Q4).

Usage: python -m suva.triage.harness --quarter "2026 Q1" [--no-decisions]
"""

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, Field

from suva.dossier import RulingDossier, build_dossier
from suva.harness import Harness
from suva.relevance import EXAMPLE_OUTPUTS
from suva.shortlist import decide

Criterion = Literal[
    "moves_case_law",
    "ruling_of_principle",
    "suva_practice",
    "transferable_general_part",
    "routine_application",
    "case_specific_evidence",
    "outside_accident_insurance",
]

INSTRUCTIONS: Final = """\
You decide for Suva, the largest Swiss accident insurer, whether its lawyers keep a new ruling of the Swiss Federal
Supreme Court. Each quarter Suva's lawyers read all rulings and keep the ones that matter for handling accident
insurance claims; they write a summary of each. Your decision builds their shortlist. Missing a ruling that they
would keep is much worse than proposing one too many: when you cannot decide, answer unsure.

The input is the dossier of the ruling: branch, bench, procedure, decision on the merits, the star "planned for the
official collection (BGE)", Suva as a party, the legal questions, the contribution with novelty and
transferability, and the rules of law with consideration and status. Use the tools before you decide:
- similar_decisions and decisions_on: Suva's own decisions on earlier rulings like this one, kept or left out,
  with Suva's summary of the kept ones. They are the best guide to Suva's practice: compare, and say which earlier
  decision this ruling follows. Always pass before = the decision date of the ruling.
- line, precedent, cited_by, search_holdings: the case law before the ruling, to check whether a rule is new,
  refines earlier case law or only restates it.
- consideration: the text of a consideration, when the dossier is not clear.

Suva's practice depends on the branch. Start from the default of the branch, then look for an exception.

Accident insurance (UVG/UVV), decided on the merits by a bench: Suva keeps about 3 in 4, also rulings that apply
settled case law, because its lawyers handle these claims every day. Default: keep. Leave out only when:
- routine_application: Suva is not a party, and the court decides a causation or evidence question of another
  insurer on the facts under settled case law; or the ruling only weighs the evidence in the simplified procedure
  (Art. 109 BGG) and the similar earlier decisions were left out.
- outside_accident_insurance: the only holdings concern court procedure (filing, service, deadlines, right of
  reply), not the insurer's procedure or benefits.

Invalidity insurance (IVG) and other branches, decided on the merits: Suva keeps about 1 in 8. Default: leave out
(routine_application, case_specific_evidence or outside_accident_insurance). Keep only when:
- moves_case_law: a holding on the general part (ATSG) or a question that accident insurance decides the same way
  is new, refines earlier case law, decides an open point or changes case law.
- ruling_of_principle: planned for BGE or decided by five judges, and its holdings bear on accident insurance.
- transferable_general_part: a rule that accident insurance applies the same way: ATSG revision, usability of the
  residual work capacity, a requirement for the expert report itself (signature, time limits, interpreter, who may
  be present).
These are no reason to keep an invalidity ruling: the income comparison of the case (LSE table, skill level,
table-wage deduction), the weighing of the medical file of the case and a referral back for more investigation,
benefits that accident insurance does not have (child pensions, supplements for minors).

In accident insurance, also name the kept criterion: moves_case_law, ruling_of_principle or suva_practice (the
point is part of Suva's daily claims handling). Suva's own decisions are not always consistent: near-identical
rulings were kept and left out. When the similar earlier decisions are split, answer unsure.

explanation: two or three sentences in German for Suva's lawyers, with the considerations (E. …) and the earlier
decisions or precedents that you compared.
"""


class TriageOutput(BaseModel):
    reason: str = Field(description="Brief scratchpad: what the tools showed and which earlier decisions compare.")
    criterion: Criterion
    decision: Literal["keep", "leave_out", "unsure"]
    analogues: list[str] = Field(description="The earlier rulings whose Suva decision you followed.")
    explanation: str


HARNESS: Final = Harness(
    "triage-v2",
    INSTRUCTIONS,
    TriageOutput,
    servers={"cases": "suva.triage.server", "graph": "suva.graph.server"},
)


def evaluate(kept: set[str], relevant: set[str]) -> str:
    hits = len(kept & relevant)
    recall, precision = hits / len(relevant), hits / len(kept) if kept else 0.0
    f2 = 5 * precision * recall / (4 * precision + recall) if hits else 0.0
    return f"{len(kept)} kept, recall {recall:.0%}, precision {precision:.0%}, F2 {f2:.2f}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--quarter", default="2026 Q1")
    parser.add_argument("--no-decisions", action="store_true", help="Hide Suva's earlier decisions (experiment).")
    parser.add_argument("--concurrency", type=int, default=16)
    args = parser.parse_args()
    if args.no_decisions:
        os.environ["SUVA_DECISIONS"] = "0"
    stem = args.quarter.replace(" ", "-")

    def read(path: str) -> dict[str, dict]:
        return {row["case"]: row for row in map(json.loads, Path(path).read_text(encoding="utf-8").splitlines())}

    rulings, extractions = read("data/rulings/rulings.jsonl"), read("data/knowledge/extractions.jsonl")
    scored = [json.loads(line)["case"] for line in Path(f"data/shortlist/{stem}.jsonl").read_text().splitlines()]
    included = {case for case in scored if (rule := decide(rulings[case])) and rule.decision == "include"}
    cases = [case for case in scored if case not in included]
    dossiers: list[RulingDossier] = [build_dossier(rulings[case], extractions[case]) for case in cases]
    outputs = asyncio.run(HARNESS.run_many(dossiers, labels=cases, concurrency=args.concurrency, skip_failures=True))

    variant = "no-decisions" if args.no_decisions else "decisions"
    path = Path(f"data/triage/{stem}-{variant}.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as out:
        for case, output in zip(cases, outputs, strict=True):
            if output is not None:
                out.write(json.dumps({"case": case} | output.model_dump(mode="json"), ensure_ascii=False) + "\n")
    failed = [case for case, output in zip(cases, outputs, strict=True) if output is None]
    decided = {case: output.decision for case, output in zip(cases, outputs, strict=True) if output is not None}
    relevant = {
        case
        for case, r in rulings.items()
        if r["quarter"] == args.quarter and r["label"] == "relevant" and case not in EXAMPLE_OUTPUTS
    }
    keep = included | set(failed) | {case for case, d in decided.items() if d == "keep"}
    unsure = {case for case, d in decided.items() if d == "unsure"}
    print(f"{variant}: {len(decided)} decided, {len(failed)} failed (kept) → {path}")
    if not args.no_decisions:
        # The submission order: first what the harness keeps (or a rule includes), then unsure, then what it would
        # leave out; by score inside each group. The set does not change, the top 30 gets more precise.
        submission = Path(f"data/shortlist/{stem}.txt")
        listed = submission.read_text(encoding="utf-8").strip().split(", ")
        rank = {"unsure": 1, "leave_out": 2}
        ordered = sorted(listed, key=lambda case: rank.get(decided.get(case, "keep"), 0))
        submission.write_text(", ".join(ordered) + "\n", encoding="utf-8")
        print(f"submission order → {submission}")
    if relevant:
        print(f"keep + unsure: {evaluate((keep | unsure) - EXAMPLE_OUTPUTS.keys(), relevant)}")
        print(f"keep only:     {evaluate(keep - EXAMPLE_OUTPUTS.keys(), relevant)}")


if __name__ == "__main__":
    main()

"""Movement harness: checks each principal holding of a new ruling against the history of case law.

DETAILS >>>
The relevance scorer judges novelty from the ruling alone; this harness looks it up. It runs in FX with the graph
tools (suva.graph.server), always with `before` = the decision date, so the check sees only earlier case law. Its
verdicts give the app the precedent chain ("what changed, against what"). The movement score (MOVEMENT) does not
predict Suva's choice: AUC 0.53 on 2025 Q4 and 0.61 on 2026 Q1, and any weight in the shortlist score lowers F2 on
Q4. Suva keeps many rulings that only restate case law, so the score stays without it. Run it on the scored
candidates of a quarter; the evaluation prints the AUC against Suva's labels.

Usage: python -m suva.graph.movement --quarter "2026 Q1"
"""

import argparse
import asyncio
import json
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, Field

from suva.graph.base import GraphBase
from suva.graph.build import GraphHolding
from suva.harness import Harness

Verdict = Literal["restates", "refines", "decides_open_point", "new_question", "departs"]
MOVEMENT: Final[dict[str, float]] = {
    "restates": 0.0,
    "refines": 0.5,
    "decides_open_point": 0.75,
    "new_question": 0.75,
    "departs": 1.0,
}

INSTRUCTIONS: Final = """\
You check whether a new ruling of the Swiss Federal Supreme Court moves social insurance case law. Suva, the Swiss
accident insurer, keeps the rulings that change what its lawyers must apply: a departure from earlier case law, a
refinement, an open point decided, a new question. A ruling that only restates settled case law and applies it to
the facts does not move the law, even when the ruling says much. Your verdicts feed Suva's shortlist and show its
lawyers which precedent a ruling moves.

The input gives the principal holdings of the ruling, with the precedents the ruling cites for each and how (links).
For each holding, look at the case law before the ruling with the graph tools, always with before = the decision
date of the ruling:
- line: the leading cases (BGE headnotes) and holdings on the provision or the concept.
- precedent: what a cited precedent held.
- cited_by: how other rulings treated a precedent.
- search_holdings: earlier holdings with similar wording.
Compare the holding with what the earlier case law held. Two or three lookups for each holding are usually enough.

verdict: restates (earlier case law held the same), refines (makes an earlier rule more precise, narrower or wider),
decides_open_point (earlier case law left the point open), new_question (no earlier case law on the point), departs
(earlier case law held otherwise). The ruling's own words count ("Präzisierung", "offengelassen", "Änderung der
Rechtsprechung"), but check them against the history. precedents: the earlier rulings or leading cases that show
the verdict ("BGE 141 V 281", "8C_123/2024"). explanation: one or two sentences in German.
"""


class MovementInput(BaseModel):
    case: str
    decided: str
    subject: str
    holdings: list[GraphHolding]


class HoldingVerdict(BaseModel):
    reference: str
    verdict: Verdict
    precedents: list[str]
    explanation: str


class MovementOutput(BaseModel):
    reason: str = Field(description="Brief scratchpad: what the lookups showed.")
    holdings: list[HoldingVerdict]

    @property
    def movement(self) -> float:
        return max((MOVEMENT[h.verdict] for h in self.holdings), default=0.0)


HARNESS: Final = Harness("movement-v1", INSTRUCTIONS, MovementOutput, servers={"graph": "suva.graph.server"})


def auc(scores: list[float], positive: list[bool]) -> float:
    """Probability that a relevant ruling scores higher than a not relevant one (ties count half)."""
    pos = [s for s, p in zip(scores, positive, strict=True) if p]
    neg = [s for s, p in zip(scores, positive, strict=True) if not p]
    pairs = [(a > b) + 0.5 * (a == b) for a in pos for b in neg]
    return sum(pairs) / len(pairs) if pairs else float("nan")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--quarter", default="2026 Q1")
    parser.add_argument("--concurrency", type=int, default=16)
    args = parser.parse_args()
    stem = args.quarter.replace(" ", "-")
    graph = GraphBase.from_env()
    cases = [
        json.loads(line)["case"]
        for line in Path(f"data/shortlist/{stem}.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    cases = [case for case in cases if graph.by_case.get(case)]
    inputs = [
        MovementInput(
            case=case,
            decided=graph.rulings[case].decided,
            subject=graph.rulings[case].subject,
            holdings=graph.by_case[case],
        )
        for case in cases
    ]
    outputs = asyncio.run(HARNESS.run_many(inputs, labels=cases, concurrency=args.concurrency, skip_failures=True))
    path = Path(f"data/graph/movement-{stem}.jsonl")
    with path.open("w", encoding="utf-8") as out:
        for case, output in zip(cases, outputs, strict=True):
            if output is not None:
                row = {"case": case, "movement": output.movement} | output.model_dump(mode="json")
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
    done = [(case, o) for case, o in zip(cases, outputs, strict=True) if o is not None]
    labels = [graph.rulings[case].label == "relevant" for case, _ in done]
    print(f"{len(done)}/{len(cases)} checked → {path}; AUC {auc([o.movement for _, o in done], labels):.2f}")


if __name__ == "__main__":
    main()

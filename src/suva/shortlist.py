"""Shortlist evaluation and the feature baseline, scored as Suva scores the hackathon.

DETAILS >>>
Suva scores the Q2 2026 list by recall and F2 (recall weighs four times precision). We mirror this on the dev
quarter 2026 Q1, where the labels are complete: every ruling not on Suva's list is not relevant. A shortlist is a
score per ruling; each cut-off is measured on the dev quarter (recall, precision, F2), and suva.relevance sets CUT_OFF.

A shortlist applies RULES first, in order: a rule that matches decides the ruling (exclude or include), with the
reason the UI shows. Hard policies stay explicit this way instead of hiding in a weighted sum. Each rule states the
precision it must keep on the labelled quarters (check_rules); measured on 2025 Q4 + 2026 Q1, Suva as a party is not
such a rule (28 of 67 rulings relevant). Only the rulings that no rule decides get a score. The feature baseline
uses no model. Its features come from docs/DOMAIN.md: insurance branch, bench size, the bger.ch "planned for BGE"
star and Suva as a party.

Usage: python -m suva.shortlist data/rulings/rulings.jsonl [--quarter "2026 Q1"]
"""

import argparse
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

from suva.candidates import is_candidate

ACCIDENT_RE: Final = re.compile(r"Unfall|accident|infortun", re.I)
INVALIDITY_RE: Final = re.compile(r"Invalid|invalidit", re.I)
NO_MERITS: Final = frozenset({"not_entered", "struck_off"})
CLERK_RE: Final = re.compile(r"Gerichtsschreiber|Greffi|Cancellier", re.I)
# Roles and titles around the names: "als präsidierendes Mitglied", "Giudice supplente", "Mmes et MM. les Juges
# fédéraux". They are removed, so only the names remain.
ROLE_RE: Final = re.compile(
    r"\b((als |in qualità di |en qualité de )?(präsidierendes Mitglied|Präsident(in)?|Présidente?|(Giudice )?Presidente|"
    r"(Einzel|Instruktions)richter(in)?|Juges? (unique|instructeur|instructrice|présidant|suppléante?s?)|"
    r"Giudice (unico|supplente)|giudice unico)|nebenamtliche[rn]? Bundesrichter(in)?|Bundesrichter(in|innen)?|"
    r"Juges? fédéra(l|ux|les?)|Giudic[ei] federal[ei]|Herr|Frau|Mmes|Mme|les|la|le)\b|\bM{1,2}\b\.?",
    re.I,
)


def bench(ruling: dict) -> int:
    """Number of judges in the composition (1, 3 or 5)."""
    names = re.split(r"[,;]| und | et | e ", ROLE_RE.sub(",", CLERK_RE.split(ruling["judges"])[0]))
    return len([name for name in names if re.search(r"[A-ZÄÖÜ]", name)])


@dataclass(frozen=True)
class Rule:
    """A policy that decides a ruling before any score."""

    name: str
    decision: Literal["exclude", "include"]
    reason: str
    applies: Callable[[dict], bool]
    # Share of the matched labelled rulings that the decision gets right. The exclusions are not perfect: Suva kept
    # 4A_106/2025 (contract law) and 8C_455/2025 (not entered, a holding on time limits).
    min_precision: float


RULES: Final = (
    Rule(
        "outside",
        "exclude",
        "Outside accident and invalidity insurance, no Suva party, no UVG/UVV.",
        lambda r: not is_candidate(r),
        0.97,
    ),
    Rule("no_merits", "exclude", "No decision on the merits.", lambda r: r["outcome"] in NO_MERITS, 0.97),
    Rule("single_judge", "exclude", "Decided by a single judge.", lambda r: bench(r) <= 1, 0.97),
    Rule(
        "bge_accident",
        "include",
        "Planned for the official collection (BGE) and in accident insurance: a ruling of principle.",
        lambda r: "*" in r["area"] and bool(ACCIDENT_RE.search(r["area"])),
        0.75,
    ),
)
INCLUDED: Final = 2.0  # above every cut-off
FEATURE_CAP: Final = 1.0  # the features together count at most this much


def decide(ruling: dict) -> Rule | None:
    """The first rule that applies to the ruling, or None when the score decides."""
    return next((rule for rule in RULES if rule.applies(ruling)), None)


def check_rules(rulings: list[dict]) -> list[str]:
    """Each rule's precision on the labelled rulings (first match decides); raise when a rule falls below its bound."""
    lines = []
    for rule in RULES:
        matched = [r for r in rulings if r["label"] in ("relevant", "not_relevant") and decide(r) is rule]
        right = sum((r["label"] == "relevant") == (rule.decision == "include") for r in matched)
        precision = right / len(matched) if matched else 1.0
        lines.append(f"rule {rule.name} ({rule.decision}): {right}/{len(matched)} right")
        if precision < rule.min_precision:
            raise ValueError(f"rule {rule.name} is right for {precision:.0%} < {rule.min_precision:.0%}: review it")
    return lines


FeatureName = Literal["branch_accident", "branch_invalidity", "branch_other", "bge_planned", "bench_five", "suva_party"]
FEATURE_POINTS: Final[dict[FeatureName, float]] = {
    "branch_accident": 0.6,
    "branch_invalidity": 0.15,
    "branch_other": 0.05,
    "bge_planned": 0.25,
    "bench_five": 0.15,
    "suva_party": 0.05,
}
"""The measured signals of the baseline (docs/DOMAIN.md, "Relevance for Suva") and their points."""


@dataclass(frozen=True)
class Feature:
    """One signal of the baseline score, with its points."""

    name: FeatureName
    points: float
    met: bool


Branch = Literal["accident", "invalidity", "other"]
BRANCH_FEATURE: Final[dict[Branch, FeatureName]] = {
    "accident": "branch_accident",
    "invalidity": "branch_invalidity",
    "other": "branch_other",
}


def branch(ruling: dict) -> Branch:
    area = ruling["area"]
    return "accident" if ACCIDENT_RE.search(area) else "invalidity" if INVALIDITY_RE.search(area) else "other"


def baseline_features(ruling: dict, points: Mapping[FeatureName, float] = FEATURE_POINTS) -> list[Feature]:
    """The features of a ruling: its branch and the three signals; the app shows them as the reason. `points` are
    the points of each feature (the experts can save their own)."""
    met: dict[FeatureName, bool] = {
        BRANCH_FEATURE[branch(ruling)]: True,
        "bge_planned": "*" in ruling["area"],
        "bench_five": bench(ruling) >= 5,
        "suva_party": bool(ruling["suva_party"]),
    }
    return [Feature(name, points[name], value) for name, value in met.items()]


def baseline_score(ruling: dict, points: Mapping[FeatureName, float] = FEATURE_POINTS) -> float:
    """The rules first; else the sum of the met features of the baseline, at most 1."""
    if rule := decide(ruling):
        return INCLUDED if rule.decision == "include" else 0.0
    return min(sum(f.points for f in baseline_features(ruling, points) if f.met), FEATURE_CAP)


@dataclass(frozen=True)
class Result:
    threshold: float
    selected: int
    recall: float
    precision: float
    f2: float
    missed: list[str]


def f_beta(precision: float, recall: float, beta: float = 2.0) -> float:
    if precision == 0 and recall == 0:
        return 0.0
    return (1 + beta**2) * precision * recall / (beta**2 * precision + recall)


def evaluate(scores: Mapping[str, float], relevant: set[str]) -> list[Result]:
    """Recall, precision and F2 for every distinct cut-off, best F2 first."""
    results = []
    for threshold in sorted(set(scores.values()) - {0.0}):
        selected = {case for case, score in scores.items() if score >= threshold}
        hits = len(selected & relevant)
        recall, precision = hits / len(relevant), hits / len(selected)
        missed = sorted(relevant - selected)
        results.append(Result(threshold, len(selected), recall, precision, f_beta(precision, recall), missed))
    return sorted(results, key=lambda r: -r.f2)


def quarter_scores(rulings: list[dict], quarter: str, score: Callable[[dict], float]) -> dict[str, float]:
    return {r["case"]: score(r) for r in rulings if r["quarter"] == quarter}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("rulings", type=Path)
    parser.add_argument("--quarter", default="2026 Q1")
    args = parser.parse_args()
    rulings = [json.loads(line) for line in args.rulings.open(encoding="utf-8")]
    print("\n".join(check_rules(rulings)))
    relevant = {r["case"] for r in rulings if r["quarter"] == args.quarter and r["label"] == "relevant"}
    results = evaluate(quarter_scores(rulings, args.quarter, baseline_score), relevant)
    for result in results[:5]:
        print(
            f"cut-off {result.threshold:.2f}: {result.selected} selected, recall {result.recall:.0%}, "
            f"precision {result.precision:.0%}, F2 {result.f2:.2f}, missed {result.missed}"
        )


if __name__ == "__main__":
    main()

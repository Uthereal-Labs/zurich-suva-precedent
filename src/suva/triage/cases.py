"""Case base for triage: Suva's earlier decisions (kept or left out) and the text of each ruling.

DETAILS >>>
A decision is a candidate ruling that the rules do not decide, with Suva's label: kept or left out (2025 Q4,
2026 Q1), or kept only (2025 Q3, from Suva's summaries; Suva's left-out rulings of that quarter are not known).
Suva publishes its list after the quarter, so every read takes `before` and shows only the decisions of the
quarters before it (suva.graph.base.label_visible). The considerations of any ruling are readable, so a harness
can check what the court said.
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from suva.candidates import is_candidate
from suva.data_map import parse_summary
from suva.dossier import build_dossier
from suva.graph.base import LATEST, TfIdf, label_visible
from suva.knowledge.source import Section, split_ruling
from suva.shortlist import decide
from suva.terminology.acts import normalize, parse_norm

REPO: Final = Path(__file__).resolve().parents[3]
MAX_CONSIDERATION_CHARS: Final = 6000


class Decision(BaseModel):
    """Suva's decision on an earlier ruling, with what the ruling held."""

    case: str
    quarter: str
    kept: bool
    branch: str
    subject: str
    outcome: str
    procedure: str
    contribution: str
    novelty: str
    principal_rules: list[str]
    norms: list[str]
    concepts: list[str]
    suva_summary: str | None  # Suva's German summary of a kept ruling


class Consideration(BaseModel):
    case: str
    reference: str
    text: str


@dataclass
class CaseBase:
    decisions: list[Decision]
    decided: dict[str, str]  # case → decision date, for every ruling
    texts: dict[str, str]  # case → full text

    @classmethod
    def load(cls, rulings_path: Path, extractions_path: Path, judgements: Path) -> "CaseBase":
        rulings = {r["case"]: r for r in map(json.loads, rulings_path.open(encoding="utf-8"))}
        summaries = {s.case: s.text_de for s in map(parse_summary, sorted(judgements.glob("Export_*.html")))}
        decisions = []
        for extraction in map(json.loads, extractions_path.open(encoding="utf-8")):
            ruling = rulings.get(extraction["case"])
            if ruling is None or ruling["label"] not in ("relevant", "not_relevant"):
                continue
            if not is_candidate(ruling) or decide(ruling) is not None:
                continue
            dossier = build_dossier(ruling, extraction)
            principal = set(extraction["contribution"]["principal"])
            rules = [c["rule"] for c in extraction["claims"] if c["id"] in principal and c["rule"]]
            decisions.append(
                Decision(
                    case=ruling["case"],
                    quarter=ruling["quarter"],
                    kept=ruling["label"] == "relevant",
                    branch=dossier.branch,
                    subject=ruling["subject"],
                    outcome=ruling["outcome"],
                    procedure=dossier.procedure,
                    contribution=dossier.contribution,
                    novelty=dossier.novelty,
                    principal_rules=[f"{r.reference}: {r.text}" for r in dossier.principal_rules],
                    norms=sorted({n for rule in rules for n in rule["norms"]}),
                    concepts=sorted({c for rule in rules for c in rule["concepts"]}),
                    suva_summary=summaries.get(ruling["case"]),
                )
            )
        return cls(
            decisions=decisions,
            decided={case: r["decided"] for case, r in rulings.items()},
            texts={case: r["text"] for case, r in rulings.items()},
        )

    @classmethod
    def from_env(cls) -> "CaseBase":
        """SUVA_DECISIONS=0 hides Suva's decisions (the experiment without the memory); the texts stay readable."""
        base = cls.load(
            Path(os.environ.get("SUVA_RULINGS", REPO / "data/rulings/rulings.jsonl")),
            Path(os.environ.get("SUVA_EXTRACTIONS", REPO / "data/knowledge/extractions.jsonl")),
            REPO / "judgements",
        )
        if os.environ.get("SUVA_DECISIONS") == "0":
            base = cls(decisions=[], decided=base.decided, texts=base.texts)
        return base

    def __post_init__(self) -> None:
        self.index = TfIdf(
            [
                f"{d.subject} {d.contribution} {' '.join(d.principal_rules)} {' '.join(d.concepts)}"
                for d in self.decisions
            ]
        )

    def visible(self, decision: Decision, before: str) -> bool:
        return label_visible(self.decided[decision.case], before)

    def similar_decisions(self, text: str, before: str = LATEST, limit: int = 8) -> list[Decision]:
        """Suva's earlier decisions on the rulings closest to a text, best first."""
        scored = zip(self.index.similarity(text), self.decisions, strict=True)
        best = sorted((p for p in scored if p[0] > 0 and self.visible(p[1], before)), key=lambda p: -p[0])
        return [decision for _, decision in best[:limit]]

    def decisions_on(self, norm: str = "", concept: str = "", before: str = LATEST) -> list[Decision]:
        """Suva's earlier decisions on rulings with a principal rule on a norm (same article) and/or a concept."""
        ref = parse_norm(norm) if norm else None
        key = (ref.act, ref.article) if ref else None
        wanted = normalize(concept)

        def matches(decision: Decision) -> bool:
            articles = {(r.act, r.article) for r in map(parse_norm, decision.norms) if r}
            by_norm = key is None or key in articles
            text = f"{' '.join(decision.concepts)} {' '.join(decision.principal_rules)}"
            return by_norm and (not wanted or wanted in normalize(text))

        return [d for d in self.decisions if self.visible(d, before) and matches(d)]

    def consideration(self, case: str, reference: str) -> Consideration:
        """The text of one consideration ("E. 4.2", also its sub-considerations "E. 4.2.1") of any ruling."""
        number = reference.removeprefix("E.").removeprefix("consid.").strip()
        paragraphs = [
            p
            for p in split_ruling(self.texts.get(case, ""))
            if p.section is Section.CONSIDERATIONS and (p.number == number or p.number.startswith(f"{number}."))
        ]
        text = " ".join(p.text for p in paragraphs)[:MAX_CONSIDERATION_CHARS]
        return Consideration(case=case, reference=reference, text=text)

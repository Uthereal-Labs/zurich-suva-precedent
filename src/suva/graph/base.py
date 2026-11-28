"""Case-law graph: rulings, leading cases and holdings with typed links, behind one read-only API.

DETAILS >>>
GraphBase loads the files of `make graph` (data/graph) once and answers from memory. Every read takes `before`
(an ISO date): a check of a ruling must see only the case law before that ruling, else the evaluation leaks. A
line of case law is the leading cases and holdings on one norm (same act and article) or one concept, oldest first.
Its methods are the contract for the MCP server (suva.graph.server) that the movement harness calls, and for the app.
"""

import math
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from suva.graph.build import GraphHolding, GraphRuling
from suva.graph.leading import LeadingCase
from suva.terminology.acts import normalize, parse_norm

REPO: Final = Path(__file__).resolve().parents[3]
LATEST: Final = "9999-12-31"
MAX_LINE: Final = 40
TOKEN_RE: Final = re.compile(r"\w{3,}")


class LeadingView(BaseModel):
    bge: str
    decided: str | None
    docket: str | None
    headnote: str  # German, else French or Italian
    norms: list[str]
    change: bool
    refinement: bool


class HoldingView(GraphHolding):
    label: str  # Suva's label of the ruling: relevant, not_relevant, unknown
    bge: str | None


class Line(BaseModel):
    """The case law on one norm or concept before a date, oldest first."""

    leading: list[LeadingView]
    holdings: list[HoldingView]


class Precedent(BaseModel):
    target: str
    leading: LeadingView | None
    ruling: GraphRuling | None
    holdings: list[HoldingView]


def article(norm: str) -> tuple[str, str] | None:
    """Act and article of a norm: "Art. 6 Abs. 2 UVG" and "Art. 6 UVG" are on the same line."""
    return (ref.act, ref.article) if (ref := parse_norm(norm)) else None


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(normalize(text))


def label_visible(decided: str, before: str) -> bool:
    """Suva publishes its list after the quarter: a label of a ruling is known only from the next quarter on."""
    year, month = int(before[:4]), int(before[5:7])
    return decided < f"{year}-{(month - 1) // 3 * 3 + 1:02d}-01"


class TfIdf:
    """Cosine similarity of TF-IDF vectors (standard library): a text search over a fixed list of documents."""

    def __init__(self, documents: list[str]) -> None:
        words = [tokens(document) for document in documents]
        frequency = Counter(token for document in words for token in set(document))
        self.idf = {token: math.log(len(words) / count) for token, count in frequency.items()}
        self.vectors = [self.vector(document) for document in words]

    def vector(self, words: list[str]) -> dict[str, float]:
        weights = {word: count * self.idf.get(word, 0.0) for word, count in Counter(words).items()}
        norm = math.sqrt(sum(w * w for w in weights.values())) or 1.0
        return {word: w / norm for word, w in weights.items()}

    def similarity(self, text: str) -> list[float]:
        """The similarity of the text to each document, in document order."""
        query = self.vector(tokens(text))
        return [sum(weight * vector.get(word, 0.0) for word, weight in query.items()) for vector in self.vectors]


@dataclass
class GraphBase:
    rulings: dict[str, GraphRuling]
    leading: dict[str, LeadingCase]
    holdings: list[GraphHolding]

    @classmethod
    def load(cls, folder: Path) -> "GraphBase":
        def read(name: str) -> list[str]:
            return (folder / name).read_text(encoding="utf-8").splitlines()

        return cls(
            rulings={r.case: r for r in map(GraphRuling.model_validate_json, read("rulings.jsonl"))},
            leading={c.bge: c for c in map(LeadingCase.model_validate_json, read("leading.jsonl"))},
            holdings=[GraphHolding.model_validate_json(line) for line in read("holdings.jsonl")],
        )

    @classmethod
    def from_env(cls) -> "GraphBase":
        return cls.load(Path(os.environ.get("SUVA_GRAPH_DIR", REPO / "data/graph")))

    def __post_init__(self) -> None:
        self.by_case: dict[str, list[GraphHolding]] = defaultdict(list)
        self.citing: dict[str, list[GraphHolding]] = defaultdict(list)
        for h in self.holdings:
            self.by_case[h.case].append(h)
            for link in h.links:
                self.citing[link.target].append(h)
        self.index = TfIdf([f"{h.text} {' '.join(h.concepts)}" for h in self.holdings])

    def leading_view(self, case: LeadingCase) -> LeadingView:
        headnote = case.headnote.get("de") or case.headnote.get("fr") or case.headnote.get("it", "")
        return LeadingView(
            bge=case.bge,
            decided=case.decided,
            docket=case.docket,
            headnote=headnote,
            norms=case.norms,
            change=case.change,
            refinement=case.refinement,
        )

    def holding_view(self, h: GraphHolding, before: str) -> HoldingView:
        """Suva publishes its list after the quarter: a label is visible only for an earlier quarter than `before`."""
        ruling = self.rulings.get(h.case)
        label = ruling.label if ruling and label_visible(ruling.decided, before) else "unknown"
        return HoldingView(**h.model_dump(), label=label, bge=ruling.bge if ruling else None)

    def precedent(self, target: str, before: str = LATEST) -> Precedent:
        """A cited precedent ("BGE 141 V 9" or "8C_123/2024"): the leading case and the holdings of its ruling."""
        leading = self.leading.get(target)
        docket = leading.docket if leading else target
        ruling = self.rulings.get(docket or "")
        visible = ruling is not None and ruling.decided < before
        return Precedent(
            target=target,
            leading=self.leading_view(leading) if leading and (leading.decided or "") < before else None,
            ruling=ruling if visible else None,
            holdings=[self.holding_view(h, before) for h in self.by_case.get(docket or "", [])] if visible else [],
        )

    def cited_by(self, target: str, before: str = LATEST) -> list[HoldingView]:
        """The holdings that cite a precedent, with the relation, oldest first."""
        return [self.holding_view(h, before) for h in self.citing.get(target, []) if h.decided < before]

    def line(self, norm: str = "", concept: str = "", before: str = LATEST) -> Line:
        """The leading cases and holdings on a norm (same article) and/or a concept, oldest first, at most MAX_LINE
        holdings (the latest)."""
        key = article(norm) if norm else None
        wanted = normalize(concept)

        def on_line(norms: list[str], text: str) -> bool:
            by_norm = key is None or any(article(n) == key for n in norms)
            return by_norm and (not wanted or wanted in normalize(text))

        leading = sorted(
            (
                self.leading_view(c)
                for c in self.leading.values()
                if (c.decided or "") < before and on_line(c.norms, " ".join(c.headnote.values()))
            ),
            key=lambda view: view.decided or "",
        )
        holdings = [
            self.holding_view(h, before)
            for h in self.holdings
            if h.decided < before and on_line(h.norms, f"{h.text} {' '.join(h.concepts)}")
        ]
        return Line(leading=leading, holdings=holdings[-MAX_LINE:])

    def search_holdings(self, text: str, before: str = LATEST, limit: int = 10) -> list[HoldingView]:
        """The holdings closest to a text (TF-IDF cosine), best first."""
        scored = [(score, h) for score, h in zip(self.index.similarity(text), self.holdings, strict=True)]
        best = sorted((pair for pair in scored if pair[0] > 0 and pair[1].decided < before), key=lambda p: -p[0])
        return [self.holding_view(h, before) for _, h in best[:limit]]

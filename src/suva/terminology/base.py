"""Term base: Suva's house terms, aligned concept terms, the official law text and the court's usage, behind one API.

DETAILS >>>
The term base is read-only and local: it loads the files that `make terms` builds (data/terminology) and the
social insurance rulings of the corpus (chambers 8C and 9C) once, and answers from memory. Its methods are the
contract for every client: the MCP server (suva.terminology.server) that a harness calls, the summary writer
(TermBase.sheet) and, later, the app. Priority for a concept: Suva's house term, then an aligned term.
"""

import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel

from suva.terminology.acts import normalize, parse_norm
from suva.terminology.align import AlignedTerm
from suva.terminology.laws import LawArticle
from suva.terminology.mine import HouseTerm

MAX_PARAGRAPH_CHARS: Final = 600
SNIPPET_CHARS: Final = 160
HEADER_CHARS: Final = 1500
CORE_KINDS: Final = frozenset({"court", "institution"})
CORE_MIN_COUNT: Final = 2
SOCIAL_CHAMBERS: Final = ("8C_", "9C_")
REPO: Final = Path(__file__).resolve().parents[3]


class ArticleTerm(BaseModel):
    """A cited provision in both languages, official wording."""

    citation_de: str
    citation_fr: str
    heading_de: str
    heading_fr: str
    text_de: str
    text_fr: str


class TermEntry(BaseModel):
    de: str
    fr: str
    source: Literal["suva", "aligned"]
    count: int


class TermSheet(BaseModel):
    """The terminology for one ruling: its cited provisions and the terms of its concepts and roles."""

    articles: list[ArticleTerm]
    terms: list[TermEntry]


class LawHit(BaseModel):
    citation: str
    heading: str
    text: str
    other_language: str  # the same paragraph in the other language


class Snippet(BaseModel):
    case: str
    text: str


class RulingUsage(BaseModel):
    rulings: int
    examples: list[Snippet]


class TermBase:
    def __init__(
        self,
        laws: list[LawArticle],
        house: list[HouseTerm],
        aligned: list[AlignedTerm],
        rulings: dict[str, list[tuple[str, str]]],
    ) -> None:
        self.laws = {(law.act, law.article): law for law in laws}
        self.house = house
        self.aligned = aligned
        self.rulings = {
            language: [(case, text, normalize(text)) for case, text in rows] for language, rows in rulings.items()
        }
        self.by_side: dict[str, list[TermEntry]] = defaultdict(list)
        for term in house:
            entry = TermEntry(de=term.de, fr=term.fr, source="suva", count=term.count)
            self.by_side[normalize(term.de)].append(entry)
            self.by_side[normalize(term.fr)].append(entry)
        for term in aligned:
            entry = TermEntry(de=term.de, fr=term.fr, source="aligned", count=len(term.cases))
            for side in (term.concept, term.de, term.fr):
                self.by_side[normalize(side)].append(entry)

    @classmethod
    def load(cls, directory: Path, rulings: Path, house_file: str = "suva-terms.jsonl") -> "TermBase":
        def rows[T: BaseModel](name: str, model: type[T]) -> list[T]:
            path = directory / name
            return [model.model_validate_json(line) for line in path.open(encoding="utf-8")] if path.exists() else []

        corpus: dict[str, list[tuple[str, str]]] = {"de": [], "fr": []}
        for ruling in map(json.loads, rulings.open(encoding="utf-8")):
            if ruling["case"].startswith(SOCIAL_CHAMBERS) and ruling["language"] in corpus:
                corpus[ruling["language"]].append((ruling["case"], ruling["text"]))
        return cls(
            rows("laws.jsonl", LawArticle),
            rows(house_file, HouseTerm),
            rows("aligned-terms.jsonl", AlignedTerm),
            corpus,
        )

    @staticmethod
    def directory() -> Path:
        return Path(os.environ.get("SUVA_TERMS_DIR", REPO / "data/terminology"))

    @classmethod
    def from_env(cls) -> "TermBase":
        """The term base of this repository; SUVA_TERMS_HOUSE selects the house-term file (experiments: Q3+Q4)."""
        return cls.load(
            cls.directory(),
            Path(os.environ.get("SUVA_RULINGS", REPO / "data/rulings/rulings.jsonl")),
            os.environ.get("SUVA_TERMS_HOUSE", "suva-terms.jsonl"),
        )

    def search_house_terms(self, query: str, limit: int = 20) -> list[HouseTerm]:
        """Suva's term pairs whose German or French side contains the query, most frequent first."""
        needle = normalize(query)
        return [t for t in self.house if needle in normalize(t.de) or needle in normalize(t.fr)][:limit]

    def search_law(self, phrase: str, language: Literal["de", "fr"], limit: int = 5) -> list[LawHit]:
        """Paragraphs of the official law text that contain the phrase, with the same paragraph in the other language."""
        needle, other = normalize(phrase), "fr" if language == "de" else "de"
        hits = []
        for law in self.laws.values():
            side, opposite = getattr(law, language), getattr(law, other)
            for number, text in side.paragraphs.items():
                if needle in normalize(text):
                    ref = parse_norm(f"Art. {law.article}{f' Abs. {number}' if number else ''} {law.act}")
                    hits.append(
                        LawHit(
                            citation=ref.cite(language) if ref else f"{law.act} {law.article}",
                            heading=side.heading,
                            text=text[:MAX_PARAGRAPH_CHARS],
                            other_language=opposite.paragraphs.get(number, "")[:MAX_PARAGRAPH_CHARS],
                        )
                    )
                    if len(hits) >= limit:
                        return hits
        return hits

    def search_rulings(self, phrase: str, language: Literal["de", "fr"], limit: int = 3) -> RulingUsage:
        """How many social insurance rulings in the language use the phrase, with short examples in context."""
        needle = normalize(phrase)
        count, examples = 0, []
        for case, text, folded in self.rulings[language]:
            if (at := folded.find(needle)) < 0:
                continue
            # Prefer a hit in the reasoning over one in the header, which names the parties and counsel.
            if (body := folded.find(needle, HEADER_CHARS)) >= 0:
                at = body
            count += 1
            if len(examples) < limit:
                start = max(0, at - SNIPPET_CHARS // 2)
                examples.append(Snippet(case=case, text=" ".join(text[start : start + SNIPPET_CHARS].split())))
        return RulingUsage(rulings=count, examples=examples)

    def sheet(self, norms: list[str], concepts: list[str]) -> TermSheet:
        """The provisions and terms for one ruling; Suva's core roles and courts are always included."""
        articles: dict[str, ArticleTerm] = {}
        for norm in norms:
            ref = parse_norm(norm)
            if ref is None or (law := self.laws.get((ref.act, ref.article))) is None:
                continue
            articles.setdefault(
                ref.cite("de"),
                ArticleTerm(
                    citation_de=ref.cite("de"),
                    citation_fr=ref.cite("fr"),
                    heading_de=law.de.heading,
                    heading_fr=law.fr.heading,
                    text_de=law.de.cited(ref),
                    text_fr=law.fr.cited(ref),
                ),
            )
        terms: dict[tuple[str, str], TermEntry] = {}
        core = [
            TermEntry(de=t.de, fr=t.fr, source="suva", count=t.count)
            for t in self.house
            if t.kind in CORE_KINDS and t.count >= CORE_MIN_COUNT
        ]
        for concept in concepts:
            entries = self.by_side.get(normalize(concept), [])
            best = [e for e in entries if e.source == "suva"] or entries
            for entry in best:
                terms.setdefault((normalize(entry.de), normalize(entry.fr)), entry)
        for entry in core:
            terms.setdefault((normalize(entry.de), normalize(entry.fr)), entry)
        return TermSheet(articles=list(articles.values()), terms=sorted(terms.values(), key=lambda e: -e.count))

    def sheet_for(self, extraction: dict) -> TermSheet:
        """The term sheet of a ruling from the norms and concepts of its rules."""
        rules = [c["rule"] for c in extraction["claims"] if c["rule"]]
        norms = list(dict.fromkeys(n for r in rules for n in r["norms"]))
        concepts = list(dict.fromkeys(c for r in rules for c in r["concepts"]))
        return self.sheet(norms, concepts)

"""Grounding: every quote becomes an exact span of its paragraph, or the claim loses it.

DETAILS >>>
Models sometimes drop an inline citation from a quote or change the word order of a sentence. A quote that matches
its paragraph exactly (after collapsing whitespace) is kept. Otherwise the aligned span of the paragraph replaces it
when the two are at least MIN_SIMILARITY alike; a quote below that, or on an unknown paragraph, is removed. A claim
without any grounded quote is removed and recorded as a gap, so every claim stays traceable to the source.
"""

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Final

from suva.knowledge.models import Extraction, Quote
from suva.knowledge.source import Paragraph

MIN_SIMILARITY: Final = 0.9


@dataclass
class GroundingReport:
    exact: int = 0
    snapped: int = 0
    removed: list[str] = field(default_factory=list)
    claims_removed: list[str] = field(default_factory=list)


def _normal(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def ground_quote(quote: str, paragraph: str) -> tuple[str, bool] | None:
    """The exact span of `paragraph` for `quote`, and whether it was already exact; None when no span is close.

    The search anchors on the longest common block, tries windows around it and keeps the most similar one,
    extended to whole words.
    """
    text, wanted = _normal(paragraph), _normal(quote)
    if wanted in text:
        return wanted, True
    anchor = SequenceMatcher(None, text, wanted, autojunk=False).find_longest_match(0, len(text), 0, len(wanted))
    if anchor.size < min(20, len(wanted) // 3):
        return None
    origin, slack = anchor.a - anchor.b, max(8, len(wanted) // 10)
    best, best_ratio = "", 0.0
    for start in range(max(0, origin - slack), min(len(text), origin + slack) + 1, 2):
        for length in range(max(1, len(wanted) - slack), len(wanted) + slack + 1, 2):
            ratio = SequenceMatcher(None, wanted, text[start : start + length], autojunk=False).ratio()
            if ratio > best_ratio:
                best, best_ratio, best_start = text[start : start + length], ratio, start
    if best_ratio < MIN_SIMILARITY:
        return None
    start, end = best_start, best_start + len(best)
    while start > 0 and not text[start - 1].isspace():
        start -= 1
    while end < len(text) and not text[end].isspace():
        end += 1
    return text[start:end].strip(), False


def ground(extraction: Extraction, paragraphs: list[Paragraph]) -> tuple[Extraction, GroundingReport]:
    by_id = {p.id: p.text for p in paragraphs}
    report = GroundingReport()
    claims = []
    for claim in extraction.claims:
        quotes = []
        for quote in claim.quotes:
            grounded = ground_quote(quote.text, by_id[quote.paragraph]) if quote.paragraph in by_id else None
            if grounded is None:
                report.removed.append(f"{claim.id}:{quote.paragraph}")
                continue
            span, exact = grounded
            report.exact += exact
            report.snapped += not exact
            quotes.append(Quote(paragraph=quote.paragraph, text=span))
        if quotes:
            claims.append(claim.model_copy(update={"quotes": quotes}))
        else:
            report.claims_removed.append(claim.id)
    kept = {claim.id for claim in claims}
    relationships = [r for r in extraction.relationships if r.source in kept and r.target in kept]
    contribution = extraction.contribution.model_copy(
        update={
            name: [c for c in getattr(extraction.contribution, name) if c in kept]
            for name in ("principal", "conditions", "exceptions")
        }
    )
    gaps = extraction.gaps + [
        f"ungrounded claim {c.id}: {c.text}" for c in extraction.claims if c.id in report.claims_removed
    ]
    update = {"claims": claims, "relationships": relationships, "contribution": contribution, "gaps": gaps}
    return extraction.model_copy(update=update), report

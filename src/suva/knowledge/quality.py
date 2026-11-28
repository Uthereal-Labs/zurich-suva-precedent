"""Quality of the extractions: mechanical checks, and a review page for each ruling next to Suva's summary.

Usage: python -m suva.knowledge.quality data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/knowledge/review
"""

import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from suva.knowledge.models import ClaimKind, Extraction
from suva.knowledge.source import Paragraph, Section, split_ruling


def _normal(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@dataclass(frozen=True)
class Checks:
    quotes: int
    inexact_quotes: list[str]
    unknown_paragraphs: list[str]
    unknown_claims: list[str]
    considerations: int
    without_disposition: list[str]

    @property
    def passed(self) -> bool:
        return not (self.inexact_quotes or self.unknown_paragraphs or self.unknown_claims or self.without_disposition)


def check(extraction: Extraction, paragraphs: list[Paragraph]) -> Checks:
    by_id = {p.id: p for p in paragraphs}
    quotes = [(claim.id, quote) for claim in extraction.claims for quote in claim.quotes]
    claim_ids = {claim.id for claim in extraction.claims}
    contribution = extraction.contribution
    references = [r.source for r in extraction.relationships] + [r.target for r in extraction.relationships]
    references += contribution.principal + contribution.conditions + contribution.exceptions
    considerations = [p.id for p in paragraphs if p.section is Section.CONSIDERATIONS]
    disposed = {d.paragraph for d in extraction.dispositions}
    return Checks(
        quotes=len(quotes),
        inexact_quotes=[
            f"{claim}:{q.paragraph}"
            for claim, q in quotes
            if q.paragraph in by_id and _normal(q.text) not in _normal(by_id[q.paragraph].text)
        ],
        unknown_paragraphs=sorted({q.paragraph for _, q in quotes if q.paragraph not in by_id}),
        unknown_claims=sorted({ref for ref in references if ref not in claim_ids}),
        considerations=len(considerations),
        without_disposition=[p for p in considerations if p not in disposed],
    )


def review_page(case: str, ruling: dict, summary: dict | None, extraction: Extraction, checks: Checks) -> str:
    """Markdown page for a person: Suva's summary first, then what the extraction says the ruling holds."""
    by_id = {p.id: p for p in split_ruling(ruling["text"])}
    lines = [f"# {case} — {ruling['label']} — {ruling['subject']}", ""]
    lines += [
        f"Outcome: {ruling['outcome']} · chamber {ruling['chamber']} · checks {'passed' if checks.passed else 'FAILED'}",
        "",
    ]
    lines += ["## Suva summary (DE)", "", summary["text_de"] if summary else "(none)", ""]
    contribution = extraction.contribution
    lines += [
        "## Contribution",
        "",
        f"novelty **{contribution.novelty}** · transferability **{contribution.transferability}** · principal {contribution.principal}",
        "",
        contribution.summary,
        "",
        f"_{contribution.reason}_",
        "",
        "## Claims",
        "",
    ]
    for claim in extraction.claims:
        refs = ", ".join(
            sorted({by_id[q.paragraph].reference or q.paragraph for q in claim.quotes if q.paragraph in by_id})
        )
        meaning = f" [{claim.rule.status}/{claim.rule.scope}/{claim.rule.force}]" if claim.rule else ""
        lines.append(f"- **{claim.id} {claim.kind}**{meaning} ({refs}): {claim.text}")
    lines += ["", "## Checks", "", f"```\n{checks}\n```", ""]
    return "\n".join(lines)


def main() -> None:
    rulings_path, extractions_path, review = map(Path, sys.argv[1:4])
    rulings = {r["case"]: r for r in map(json.loads, rulings_path.open(encoding="utf-8"))}
    summaries = {s["case"]: s for s in json.loads(Path("docs/data-map.json").read_text(encoding="utf-8"))["summaries"]}
    review.mkdir(parents=True, exist_ok=True)
    totals: Counter[str] = Counter()
    for line in extractions_path.open(encoding="utf-8"):
        row = json.loads(line)
        case = row.pop("case")
        grounding = row.pop("grounding", {})
        totals["quotes snapped"] += grounding.get("snapped", 0)
        totals["claims removed (ungrounded)"] += len(grounding.get("claims_removed", []))
        extraction = Extraction.model_validate(row)
        result = check(extraction, split_ruling(rulings[case]["text"]))
        totals["rulings"] += 1
        totals["passed"] += result.passed
        totals["quotes"] += result.quotes
        totals["inexact quotes"] += len(result.inexact_quotes)
        totals["unknown paragraphs"] += len(result.unknown_paragraphs)
        totals["unknown claim refs"] += len(result.unknown_claims)
        totals["considerations"] += result.considerations
        totals["without disposition"] += len(result.without_disposition)
        totals["rule_of_law claims"] += sum(c.kind is ClaimKind.RULE_OF_LAW for c in extraction.claims)
        page = review_page(case, rulings[case], summaries.get(case), extraction, result)
        (review / f"{case.replace('/', '-')}.md").write_text(page, encoding="utf-8")
    print(json.dumps(totals, indent=1))


if __name__ == "__main__":
    main()

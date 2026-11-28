"""Map the challenge data: Suva's human summaries (HTML) and the relevance labels (XLSX).

Usage: python -m suva.data_map judgements docs/data-map.json
"""

import html
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path

import openpyxl

LABELS_FILE = "BG_Urteile_2025_Q4_2026_Q1.xlsx"

# A Federal Supreme Court case number, for example "8C_178/2025".
CASE_RE = re.compile(r"\b(\d{1,2}[A-Z])_(\d+)/(\d{4})\b")
# The bger.ch link holds the decision date and the case: aza://09-07-2025-8C_178-2025
AZA_RE = re.compile(r"aza://(\d{2})-(\d{2})-(\d{4})-(\d{1,2}[A-Z])_(\d+)-(\d{4})")
# One exported title omits the chamber: "BGer-Urteil 458/2025 vom 18. November 2025".
BARE_CASE_RE = re.compile(r"BGer-Urteil (\d+)/(\d{4})")


@dataclass(frozen=True)
class Summary:
    file: str
    case: str
    decided: date
    title: str
    text_de: str
    text_fr: str
    author: str
    link: str


@dataclass(frozen=True)
class Label:
    quarter: str
    case: str
    """The case number, or the original title when the ruling is not a federal one."""
    title: str
    created: date
    federal: bool


def html_text(fragment: str) -> str:
    """Plain text of an HTML fragment, with whitespace collapsed."""
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment))).strip()


def _sections(page: str) -> dict[str, str]:
    """Split an export into its <h2> sections. The last section may end without <hr>."""
    parts = re.split(r"<h2>(.*?)</h2>", page, flags=re.S)
    return {
        html_text(name): re.split(r"<hr>|</body>", body)[0] for name, body in zip(parts[1::2], parts[2::2], strict=True)
    }


def parse_summary(path: Path) -> Summary:
    page = path.read_text(encoding="utf-8")
    title_match = re.search(r"<h1>(.*?)</h1>", page, re.S)
    title = html_text(title_match.group(1)) if title_match else ""
    sections = _sections(page)
    link_section = sections.get("Link zum Urteil", "")
    href = re.search(r'href="([^"]+)"', link_section)
    link = html.unescape(href.group(1)) if href else html_text(link_section)
    aza = AZA_RE.search(link)
    if aza is None:
        raise ValueError(f"{path.name}: no aza:// reference in the ruling link")
    day, month, year, chamber, number, case_year = aza.groups()
    return Summary(
        file=path.name,
        case=f"{chamber}_{number}/{case_year}",
        decided=date(int(year), int(month), int(day)),
        title=title,
        text_de=html_text(sections.get("Text DE", "")),
        text_fr=html_text(sections.get("Text FR", "")),
        author=html_text(sections.get("Autor", "")),
        link=link,
    )


def _normalise_case(title: str) -> tuple[str, bool]:
    if match := CASE_RE.search(title):
        return "{}_{}/{}".format(*match.groups()), True
    if match := BARE_CASE_RE.search(title):
        # The only bare number in the labels is an 8C ruling (its summary links to 8C_458/2025).
        return f"8C_{match.group(1)}/{match.group(2)}", True
    return title, False


def parse_labels(path: Path) -> list[Label]:
    sheet = openpyxl.load_workbook(path, read_only=True).worksheets[0]
    labels = []
    for quarter, title, created, _link in sheet.iter_rows(min_row=2, max_col=4, values_only=True):
        if not title:
            continue
        if not isinstance(created, datetime):
            raise ValueError(f"{path.name}: row {title!r} has no creation date")
        case, federal = _normalise_case(str(title))
        labels.append(Label(str(quarter), case, str(title), created.date(), federal))
    return labels


def quarter_of(day: date) -> str:
    return f"{day.year} Q{(day.month - 1) // 3 + 1}"


def build_map(judgements: Path) -> dict:
    summaries = [parse_summary(p) for p in sorted(judgements.glob("Export_*.html"))]
    labels = parse_labels(judgements / LABELS_FILE)
    summarised = {s.case for s in summaries}
    labelled = {label.case for label in labels}
    return {
        "summaries": [
            asdict(s) | {"labelled": s.case in labelled, "quarter": quarter_of(s.decided)} for s in summaries
        ],
        "labels": [asdict(label) | {"summarised": label.case in summarised} for label in labels],
        "counts": {
            "summaries": len(summaries),
            "labels": len(labels),
            "labelled_and_summarised": len(summarised & labelled),
            "labelled_only": len(labelled - summarised),
            "summarised_only": len(summarised - labelled),
        },
    }


def main() -> None:
    judgements, out = Path(sys.argv[1]), Path(sys.argv[2])
    data = build_map(judgements)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(json.dumps(data["counts"]))


if __name__ == "__main__":
    main()

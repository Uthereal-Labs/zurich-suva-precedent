"""Parse the saved bger.ch daily lists and compare them with the crawl.

DETAILS >>>
Each list (`data/bger/lists/<publication date>.html`) is a table. A ruling row holds the decision date, the
case link and the legal area; the next row holds the subject. The page says that a star marks rulings planned
for the official collection (BGE), but no list from July 2025 to November 2026 has one. The lists are the official index, so a case that is in a list but not in the crawl
is missing from the crawl.

Usage: python -m suva.publications data/bger data/rulings [--start 2025-07-01] [--end 2026-06-30]
"""

import argparse
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Final

from suva.data_map import html_text, quarter_of

ROW_RE: Final = re.compile(
    r"<tr[^>]*>\s*<td[^>]*>.*?</td>\s*<td[^>]*>(?P<decided>\d{2}\.\d{2}\.\d{4})</td>\s*"
    r"<td[^>]*>\s*<a href=\"(?P<url>[^\"]+)\">(?P<case>[^<]+)</a>\s*</td>\s*<td[^>]*>.*?</td>\s*"
    r"<td[^>]*>(?P<area>.*?)</td>\s*</tr>\s*<tr[^>]*>(?P<subject>.*?)</tr>",
    re.S,
)


@dataclass(frozen=True)
class Publication:
    case: str
    decided: date
    published: date
    area: str
    subject: str
    url: str


def parse_list(page: str, published: date) -> list[Publication]:
    return [
        Publication(
            case=html_text(m["case"]),
            decided=datetime.strptime(m["decided"], "%d.%m.%Y").date(),
            published=published,
            area=html_text(m["area"]),
            subject=html_text(m["subject"]),
            url=m["url"].replace("&amp;", "&"),
        )
        for m in ROW_RE.finditer(page)
    ]


def load_publications(bger: Path) -> dict[str, Publication]:
    """Map each case to its first publication in the saved lists."""
    publications: dict[str, Publication] = {}
    for path in sorted((bger / "lists").glob("*.html")):
        for publication in parse_list(path.read_text(encoding="utf-8"), date.fromisoformat(path.stem)):
            publications.setdefault(publication.case, publication)
    return publications


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("bger", type=Path)
    parser.add_argument("rulings", type=Path)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2025, 7, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 6, 30))
    args = parser.parse_args()

    publications = load_publications(args.bger)
    listed = {case: p for case, p in publications.items() if args.start <= p.decided <= args.end}
    index = [
        json.loads(line)
        for name in ("index.jsonl", "bger-index.jsonl")
        if (args.rulings / name).exists()
        for line in (args.rulings / name).open(encoding="utf-8")
    ]
    crawled = {case for meta in index for case in meta["reference"]}
    missing = sorted(set(listed) - crawled, key=lambda case: listed[case].decided)
    in_period = {meta["reference"][0] for meta in index if args.start <= date.fromisoformat(meta["date"]) <= args.end}
    extra = sorted(in_period - set(listed))

    with (args.bger / "publications.jsonl").open("w", encoding="utf-8") as out:
        out.writelines(json.dumps(asdict(p), default=str, ensure_ascii=False) + "\n" for p in publications.values())
    lag = sorted((p.published - p.decided).days for p in listed.values())
    print(f"lists: {len(list((args.bger / 'lists').glob('*.html')))}, rulings decided in the period: {len(listed)}")
    print("by decision quarter:", dict(sorted(Counter(quarter_of(p.decided) for p in listed.values()).items())))
    print(f"publication lag in days: median {lag[len(lag) // 2]}, 95th {lag[int(len(lag) * 0.95)]}, max {lag[-1]}")
    print(f"in the lists, not in the crawl: {len(missing)} {missing[:30]}")
    print(f"in the crawl, not in the lists: {len(extra)} {extra[:30]}")
    (args.bger / "missing.json").write_text(json.dumps([asdict(listed[c]) for c in missing], default=str, indent=1))


if __name__ == "__main__":
    main()

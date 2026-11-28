"""Leading cases (BGE): the official collection of the Federal Supreme Court, with headnotes, dockets and norms.

DETAILS >>>
Each leading case has its citation ("BGE 151 V 100") and its headnote (Regeste) in German, French and Italian in the
search metadata (suva.crawl, hierarchy CH_BGE_007 = part V, social insurance). The text header names the ruling the
case was published from: "… 9C_37/2024 vom 15. Januar 2025 Regeste …"; dockets before 2007 look like "U 106/04",
and old cases give only the date. The headnote starts with the norms, which suva.terminology.acts resolves.

Usage: python -m suva.graph.leading data/leading data/graph/leading.jsonl
"""

import argparse
import json
import re
from datetime import date
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from suva.data_map import html_text
from suva.terminology.acts import parse_norm

DOCKET_RE: Final = re.compile(r"\b(\d{1,2}[A-Z]_\d+/\d{4}|[A-Z]{1,2} \d+/\d{2})\b")
CITATION_RE: Final = re.compile(r"\bBGE (\d{1,3}) ([IV]+[ab]?) (\d+)\b")
# Headnote norms: "Art. 8 Abs. 1 BV; Art. 4 Abs. 1 IVG in Verbindung mit Art. 6-8 ATSG; …". Parts end at ";", at
# "in Verbindung mit" / "i.V.m." and at "und" or "," before the next article.
NORM_SPLIT_RE: Final = re.compile(r";|\s(?:in Verbindung mit|i\.V\.m\.|und|sowie)\s(?=Art)|,\s(?=Art)")
CHANGE_RE: Final = re.compile(
    r"Änderung der Rechtsprechung|Praxisänderung|changement de jurisprudence|cambiamento della giurisprudenza"
)
REFINEMENT_RE: Final = re.compile(
    r"Präzisierung der Rechtsprechung|précision de (?:la )?jurisprudence|precisazione della giurisprudenza"
)
MONTHS: Final = {
    name: number
    for number, names in enumerate(
        (
            ("januar", "janvier", "gennaio"),
            ("februar", "février", "febbraio"),
            ("märz", "mars", "marzo"),
            ("april", "avril", "aprile"),
            ("mai", "mai", "maggio"),
            ("juni", "juin", "giugno"),
            ("juli", "juillet", "luglio"),
            ("august", "août", "agosto"),
            ("september", "septembre", "settembre"),
            ("oktober", "octobre", "ottobre"),
            ("november", "novembre", "novembre"),
            ("dezember", "décembre", "dicembre"),
        ),
        1,
    )
    for name in names
}
DATE_RE: Final = re.compile(r"\b(?:vom|du|del) (\d{1,2})\.? ?(?:er )?([A-Za-zäéû]+) (\d{4})\b")
MAX_NORM_WORDS: Final = 14
REGESTE_RE: Final = re.compile(r"\bReg(?:este|esto)\b", re.I)


class LeadingCase(BaseModel):
    bge: str  # "BGE 151 V 100"
    volume: int
    part: str
    page: int
    decided: str | None  # ISO date of the original ruling, when the header names it
    docket: str | None
    language: str
    headnote: dict[str, str]  # language → headnote text
    norms: list[str]  # German citations ("Art. 6 Abs. 2 UVG"), resolved by suva.terminology.acts
    change: bool  # the headnote marks a change of case law
    refinement: bool  # the headnote marks a refinement (Präzisierung) of case law


def header(text: str) -> str:
    """The text before the headnote: citation, court, parties, docket and date."""
    match = REGESTE_RE.search(text)
    return text[: match.start()] if match else text[:600]


def decision_date(text: str) -> str | None:
    match = DATE_RE.search(header(text))
    if match is None or (month := MONTHS.get(match[2].lower())) is None:
        return None
    try:
        return date(int(match[3]), month, int(match[1])).isoformat()
    except ValueError:
        return None


def headnote_norms(headnote: str) -> list[str]:
    """The norms that the headnote names, in German citation form, for the acts of suva.terminology.acts."""
    norms = []
    for part in NORM_SPLIT_RE.split(headnote):
        words = part.split()[:MAX_NORM_WORDS]
        # The longest prefix that ends with an act: "Art. 44 ATSG in der ab 1. Januar 2022 geltenden Fassung".
        prefixes = (parse_norm(" ".join(words[:n])) for n in range(len(words), 1, -1))
        if (ref := next((r for r in prefixes if r), None)) and (cited := ref.cite("de")) not in norms:
            norms.append(cited)
    return norms


def parse_leading(meta: dict, text: str) -> LeadingCase | None:
    match = CITATION_RE.search(" ".join(meta["reference"]))
    if match is None:
        return None
    headnote = {
        language: " ".join(html_text(value).removeprefix("Regeste").removeprefix("Regesto").split())
        for language, value in (meta.get("abstract") or {}).items()
        if value
    }
    dockets = DOCKET_RE.findall(header(text))
    return LeadingCase(
        bge=match[0],
        volume=int(match[1]),
        part=match[2],
        page=int(match[3]),
        decided=decision_date(text),
        docket=dockets[0] if dockets else None,
        language=meta.get("language") or "",
        headnote=headnote,
        norms=headnote_norms(headnote.get("de", "")),
        change=bool(CHANGE_RE.search(" ".join(headnote.values()))),
        refinement=bool(REFINEMENT_RE.search(" ".join(headnote.values()))),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("crawl", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    cases = []
    for meta in map(json.loads, (args.crawl / "index.jsonl").open(encoding="utf-8")):
        text = html_text((args.crawl / "html" / f"{meta['id']}.html").read_text(encoding="utf-8", errors="replace"))
        if case := parse_leading(meta, text):
            cases.append(case)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as out:
        out.writelines(case.model_dump_json() + "\n" for case in cases)
    with_docket = sum(c.docket is not None for c in cases)
    with_date = sum(c.decided is not None for c in cases)
    with_norms = sum(bool(c.norms) for c in cases)
    changes, refinements = sum(c.change for c in cases), sum(c.refinement for c in cases)
    print(
        f"{len(cases)} leading cases: docket {with_docket}, date {with_date}, norms {with_norms}, "
        f"changes {changes}, refinements {refinements} → {args.out}"
    )


if __name__ == "__main__":
    main()

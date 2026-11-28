"""Parse crawled Federal Supreme Court rulings into metadata and join the Suva labels.

DETAILS >>>
A ruling page is a list of `div.para` blocks in German, French or Italian. The header has fixed blocks in a
fixed order: composition, parties, subject, then the facts. The operative part (Dispositiv) starts with
"Demnach erkennt/verfügt", "Par ces motifs" or "Per questi motivi". Law citations are `span.artref`,
cited precedents are `a.bgeref_id`.

Labels follow the decision quarter (see docs/DATA.md). Suva's list is complete for 2025 Q4 and 2026 Q1,
so every other ruling of these quarters is not relevant.

Usage: python -m suva.rulings data/rulings judgements [data/bger]
"""

import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field, replace
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Final

from suva.data_map import LABELS_FILE, html_text, parse_labels, parse_summary, quarter_of
from suva.publications import Publication, load_publications

LABELLED_QUARTERS: Final = {"2025 Q4", "2026 Q1"}
SUMMARY_QUARTERS: Final = {"2025 Q3"}
TARGET_QUARTERS: Final = {"2026 Q2"}

BGER_URL: Final = (
    "https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index.php"
    "?highlight_docid=aza://{date}-{case}&lang=de&zoom=&type=show_document"
)

COMPOSITION_RE: Final = re.compile(r"^(Besetzung|Composition|Composizione)$")
PARTIES_RE: Final = re.compile(
    r"^(Verfahrensbeteiligte|Participants à la procédure|Partecipanti al procedimento|Parti)$"
)
SUBJECT_RE: Final = re.compile(r"^(Gegenstand|Objet|Oggetto)$")
# The subject block ends with the facts, or directly with the considerations in short rulings.
SUBJECT_END_RE: Final = re.compile(
    r"^(Sachverhalt|Faits|Fatti|In fatto|Erwägung(en)?|Considérants?( en (fait|droit))?|Considerando|Ritenuto\b.*)\s*:?$",
    re.I,
)
# Introduces the operative part. Single-judge rulings use "erkennt/verfügt die Präsidentin:" or "Ordonne :".
OPERATIVE_RE: Final = re.compile(
    r"^(Demnach|Par ces motifs|Per questi motivi|Ordonne\s*:)"
    r"|\b(erkennt|verfügt|entscheidet|fest|prononce|pronuncia|ordonne)\b[^.]*[:,]$",
    re.I,
)
OPERATIVE_INTRO_MAX: Final = 150
# The lower court follows the subject as "<appeal> gegen/contre/contro <decision>", after a comma.
LOWER_COURT_RE: Final = re.compile(
    r"(^|,\s*)(?=[^,]*\b(\w*beschwerde\w*|\w*gesuch\w*|recours|demande|requête|ricorso|domanda|istanza)\b"
    r"[^,]*\b(gegen|contre|contro)\b)",
    re.I,
)
SUVA_RE: Final = re.compile(
    r"\bSuva\b|Schweizerische Unfallversicherungsanstalt|Caisse nationale suisse d'assurance|\bCNA\b"
    r"|Istituto nazionale svizzero di assicurazione|\bINSAI\b",
    re.I,
)
# Statute abbreviations in French and Italian mapped to the German one, so counts add up across languages.
SR_NUMBER_RE: Final = re.compile(r"[;,]?\s*\b(?:SR|RS)\s+[\d.]+\W*$")
LAW_ALIASES: Final = {
    "LAA": "UVG", "LAINF": "UVG", "OLAA": "UVV", "OAINF": "UVV", "LPGA": "ATSG", "LAI": "IVG", "RAI": "IVV",
    "LAVS": "AHVG", "LPP": "BVG", "LAMal": "KVG", "LACI": "AVIG", "LAM": "MVG", "LTF": "BGG", "Cst.": "BV",
    "CC": "ZGB", "CO": "OR", "CP": "StGB", "CPP": "StPO", "CPC": "ZPO", "PA": "VwVG",
}  # fmt: skip


class Outcome(StrEnum):
    DISMISSED = "dismissed"
    PARTLY_ALLOWED = "partly_allowed"
    ALLOWED = "allowed"
    NOT_ENTERED = "not_entered"
    STRUCK_OFF = "struck_off"
    OTHER = "other"


# Checked in order: "teilweise gutgeheissen" must win over "gutgeheissen".
OUTCOME_PATTERNS: Final = [
    (Outcome.PARTLY_ALLOWED, re.compile(r"teilweise gutgeheissen|partiellement admis|parzialmente accolt", re.I)),
    (Outcome.NOT_ENTERED, re.compile(r"nicht eingetreten|irrecevable|inammissibil", re.I)),
    (Outcome.STRUCK_OFF, re.compile(r"abgeschrieben|rayée? du rôle|stralciat", re.I)),
    (Outcome.DISMISSED, re.compile(r"abgewiesen|rejetée?|respint", re.I)),
    (Outcome.ALLOWED, re.compile(r"gutgeheissen|admise?\b|accolt", re.I)),
]


class Label(StrEnum):
    RELEVANT = "relevant"
    NOT_RELEVANT = "not_relevant"
    UNKNOWN = "unknown"
    TARGET = "target"


@dataclass(frozen=True)
class Ruling:
    id: str
    case: str
    cases: list[str]
    decided: date
    quarter: str
    chamber: str
    chamber_name: str
    language: str
    label: Label
    bger_url: str
    source_url: str
    scrapedate: str
    subject: str
    lower_court: str
    parties: str
    suva_party: bool
    judges: str
    outcome: Outcome
    operative_part: str
    laws_cited: dict[str, int] = field(default_factory=dict)
    precedents_cited: list[str] = field(default_factory=list)
    # From the bger.ch daily lists (suva.publications), when they are saved.
    published: date | None = None
    area: str = ""
    text: str = ""


def _block(paragraphs: list[str], start: re.Pattern[str], end: re.Pattern[str]) -> list[str]:
    """Return the paragraphs after the first `start` heading, up to the next `end` heading."""
    begin = next((i for i, p in enumerate(paragraphs) if start.match(p)), None)
    if begin is None:
        return []
    stop = next((i for i in range(begin + 1, len(paragraphs)) if end.match(paragraphs[i])), len(paragraphs))
    return paragraphs[begin + 1 : stop]


def parse_ruling(page: str, meta: dict) -> Ruling:
    """Build a ruling from its HTML page and its search metadata. The label is set by `label_of`."""
    paragraphs = [text for part in re.split(r'<div class="para">', page)[1:] if (text := html_text(part))]
    composition = _block(paragraphs, COMPOSITION_RE, PARTIES_RE)
    parties = _block(paragraphs, PARTIES_RE, SUBJECT_RE)
    subject_text = " ".join(_block(paragraphs, SUBJECT_RE, SUBJECT_END_RE))
    lower_court = LOWER_COURT_RE.search(subject_text)
    intros = [i for i, p in enumerate(paragraphs) if len(p) <= OPERATIVE_INTRO_MAX and OPERATIVE_RE.search(p)]
    operative = paragraphs[intros[-1] : intros[-1] + 6] if intros else []
    operative_text = " ".join(operative)
    outcome = next((o for o, pattern in OUTCOME_PATTERNS if pattern.search(operative_text)), Outcome.OTHER)
    laws = Counter()
    for ref in re.findall(r'<span class="artref">(.*?)</span>', page, re.S):
        # A full title ends with the abbreviation and the SR number: "[…, AVV; SR 823.111]". Keep the abbreviation.
        words = SR_NUMBER_RE.sub("", html_text(ref)).split()
        name = words[-1].strip("[](),;") if words else ""
        # Skip references whose statute name sits outside the link (only an article number is left).
        if name and not name.isdigit():
            laws[LAW_ALIASES.get(name, name)] += 1
    decided = date.fromisoformat(meta["date"])
    case = meta["reference"][0]
    return Ruling(
        id=meta["id"],
        case=case,
        cases=meta["reference"],
        decided=decided,
        quarter=quarter_of(decided),
        chamber=meta["hierarchy"][-1].removeprefix("CH_BGer_"),
        chamber_name=re.sub(r"\s+\d{2}\.\d{2}\.\d{4}.*$", "", meta["title"]["de"]).removeprefix("Bundesgericht "),
        language=meta["language"],
        label=Label.UNKNOWN,
        bger_url=BGER_URL.format(date=decided.strftime("%d-%m-%Y"), case=case.replace("/", "-")),
        source_url=meta["attachment"]["content_url"],
        scrapedate=meta.get("scrapedate", ""),
        # Revision requests start with the appeal itself: keep the whole block as the subject.
        subject=(subject_text[: lower_court.start()] if lower_court else "").rstrip(" ,") or subject_text,
        lower_court=subject_text[lower_court.end() :] if lower_court else "",
        parties=" ".join(parties),
        suva_party=bool(SUVA_RE.search(" ".join(parties))),
        judges=" ".join(composition),
        outcome=outcome,
        operative_part=operative_text,
        laws_cited=dict(laws.most_common()),
        precedents_cited=[html_text(r) for r in re.findall(r'<a class="bgeref_id"[^>]*>(.*?)</a>', page, re.S)],
        text="\n".join(paragraphs),
    )


def label_of(ruling: Ruling, relevant: set[str], summarised: set[str]) -> Label:
    known = any(case in relevant or case in summarised for case in ruling.cases)
    if ruling.quarter in LABELLED_QUARTERS:
        return Label.RELEVANT if known else Label.NOT_RELEVANT
    if ruling.quarter in SUMMARY_QUARTERS and known:
        return Label.RELEVANT
    if ruling.quarter in TARGET_QUARTERS:
        return Label.TARGET
    return Label.UNKNOWN


def main() -> None:
    data, judgements = Path(sys.argv[1]), Path(sys.argv[2])
    bger = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    publications: dict[str, Publication] = load_publications(bger) if bger else {}
    relevant = {label.case for label in parse_labels(judgements / LABELS_FILE) if label.federal}
    summarised = {parse_summary(path).case for path in judgements.glob("Export_*.html")}
    # bger-index.jsonl holds the rulings that only bger.ch has (suva.bger rulings).
    index = [
        json.loads(line)
        for name in ("index.jsonl", "bger-index.jsonl")
        if (data / name).exists()
        for line in (data / name).open(encoding="utf-8")
    ]

    rulings = []
    for meta in index:
        ruling = parse_ruling((data / "html" / f"{meta['id']}.html").read_text(encoding="utf-8"), meta)
        publication = publications.get(ruling.case)
        rulings.append(
            replace(
                ruling,
                label=label_of(ruling, relevant, summarised),
                published=publication.published if publication else None,
                area=publication.area if publication else "",
            )
        )
    with (data / "rulings.jsonl").open("w", encoding="utf-8") as out:
        out.writelines(json.dumps(asdict(r), ensure_ascii=False, default=str) + "\n" for r in rulings)

    crawled = {case for r in rulings for case in r.cases}
    missing = sorted((relevant | summarised) - crawled)
    print(json.dumps(Counter(f"{r.quarter} {r.label}" for r in rulings), indent=1, sort_keys=True))
    for language in sorted({r.language for r in rulings}):
        group = [r for r in rulings if r.language == language]
        share = {
            name: f"{sum(bool(getattr(r, name)) for r in group) / len(group):.1%}"
            for name in ("subject", "parties", "judges", "lower_court", "operative_part")
        }
        share["published"] = f"{sum(r.published is not None for r in group) / len(group):.1%}"
        share["outcome"] = f"{sum(r.outcome != Outcome.OTHER for r in group) / len(group):.1%}"
        print(language, len(group), share)
    if missing:
        raise SystemExit(f"labelled or summarised cases not crawled: {missing}")


if __name__ == "__main__":
    main()

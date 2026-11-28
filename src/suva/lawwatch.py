"""Law watch: the changes of the watched acts on Fedlex, and the open business of the Federal Assembly that names them.

DETAILS >>>
A refresh works in diff mode. One SPARQL query lists the consolidated versions of the watched acts. Only a version that
is not in the database is downloaded (German and French XML) and compared, paragraph by paragraph, with the version
before it. So a refresh without a new version downloads no law text. The first refresh starts from the newest version
of each act before HISTORY_DAYS ago and builds the history from there. A version with a future date is adopted but not
in force yet. The business of the Federal Assembly comes from its OData service; each refresh replaces it.

Usage: python -m suva.lawwatch   (make law-watch; the API runs it every day when SUVA_LAW_WATCH=on)
"""

import json
import logging
import re
import threading
import time
import urllib.parse
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
from typing import Final, Literal

from pydantic import BaseModel
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from suva.crawl import http_request
from suva.db import database_url, engine, schema, upgrade
from suva.terminology.acts import ACTS, Act
from suva.terminology.laws import AKN, LANGUAGES, SPARQL_URL, LawSide, parse_articles, text

WATCHED_ACTS: Final = ("UVG", "UVV", "ATSG", "ATSV", "IVG", "IVV")
HISTORY_DAYS: Final = 730
PAUSE_SECONDS: Final = 0.5  # at most two requests per second to a source
REFRESH_HOURS: Final = 24
VERSIONS: Final = """\
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
SELECT ?act ?date ?language ?file WHERE {{
  VALUES ?act {{ {acts} }}
  ?consolidation jolux:isMemberOf ?act ; jolux:dateApplicability ?date ; jolux:isRealizedBy ?expression .
  ?expression jolux:language ?language ; jolux:isEmbodiedBy ?manifestation .
  ?manifestation jolux:isExemplifiedBy ?file .
  FILTER(CONTAINS(STR(?file), "/xml/"))
}}"""
LANGUAGE_URI: Final = "http://publications.europa.eu/resource/authority/language/"
ARTICLE_RE: Final = re.compile(r"(\d+)([a-z]*)$")
JOINED_RE: Final = re.compile(r"(?<=[a-z\d])(?:und|et)(?=\d)")

ODATA_URL: Final = "https://ws.parlament.ch/odata.svc/Business"
BUSINESS_URL: Final = "https://www.parlament.ch/{language}/ratsbetrieb/suche-curia-vista/geschaeft?AffairId={id}"
ParliamentKind = Literal["bill", "initiative", "motion", "postulate", "interpellation"]
KINDS: Final[dict[int, ParliamentKind]] = {
    1: "bill",  # Geschäft des Bundesrates
    3: "initiative",  # Standesinitiative
    4: "initiative",  # Parlamentarische Initiative
    5: "motion",
    6: "postulate",
    8: "interpellation",
    9: "interpellation",  # Dringliche Interpellation
}
DONE_STATUS: Final = 229  # "Erledigt"
PAGE: Final = 200
# The server filter is a coarse substring match (it ignores case: "Staatsvertrag" holds "ATSV"); NAMES decides.
SEARCH_WORDS: Final = (
    *WATCHED_ACTS,
    "Unfallversicherung",
    "Invalidenversicherung",
    "Teil des Sozialversicherungsrechts",
)
NAMES: Final = {
    "UVG": r"\bUVG\b|Unfallversicherungsgesetz|Bundesgesetz(?:es)? über die Unfallversicherung",
    "UVV": r"\bUVV\b|Verordnung über die Unfallversicherung",
    "ATSG": r"\bATSG\b|Bundesgesetz(?:es)? über den Allgemeinen Teil des Sozialversicherungsrechts",
    "ATSV": r"\bATSV\b|Verordnung über den Allgemeinen Teil des Sozialversicherungsrechts",
    "IVG": r"\bIVG\b|Invalidenversicherungsgesetz|Bundesgesetz(?:es)? über die Invalidenversicherung",
    "IVV": r"\bIVV\b|Verordnung über die Invalidenversicherung",
}
NAME_RES: Final = {act: re.compile(pattern) for act, pattern in NAMES.items()}
ODATA_DATE_RE: Final = re.compile(r"/Date\((-?\d+)")

ChangeKind = Literal["added", "changed", "removed"]
Fetch = Callable[[str, str | None], bytes]  # url, Accept header → body
logger = logging.getLogger(__name__)


class VersionArticle(BaseModel):
    de: LawSide
    fr: LawSide


class ParagraphChange(BaseModel):
    """One paragraph that a version adds, changes or removes; an empty text means that the paragraph is missing."""

    article: str
    paragraph: str
    kind: ChangeKind
    de_before: str
    de_after: str
    fr_before: str
    fr_after: str


def fetch_politely(url: str, accept: str | None) -> bytes:
    time.sleep(PAUSE_SECONDS)
    return http_request(url, accept=accept)


def parse_version(de: bytes, fr: bytes) -> tuple[str, str, dict[str, VersionArticle]]:
    """The German and French title of the act, and its articles that exist in both languages. A joined paragraph
    number has one form in both languages ("3 und 4", "3 et 4" → "3-4"), so the two sides of a paragraph meet."""
    sides = parse_articles(de), parse_articles(fr)
    for side in (s for articles in sides for s in articles.values()):
        side.paragraphs = {JOINED_RE.sub("-", number): content for number, content in side.paragraphs.items()}
    titles = [text(ET.fromstring(xml).find(f".//{AKN}docTitle")) for xml in (de, fr)]
    articles = {n: VersionArticle(de=sides[0][n], fr=sides[1][n]) for n in sides[0] if n in sides[1]}
    return titles[0], titles[1], articles


def diff_versions(before: dict[str, VersionArticle], after: dict[str, VersionArticle]) -> list[ParagraphChange]:
    """The paragraphs that differ between two versions of an act, in the order of the newer version."""
    changes = []
    for number in [*after, *(n for n in before if n not in after)]:
        versions = {"after": after.get(number), "before": before.get(number)}
        sides = {
            f"{language}_{when}": getattr(article, language).paragraphs if article else {}
            for when, article in versions.items()
            for language in ("de", "fr")
        }
        for paragraph in dict.fromkeys(p for side in sides.values() for p in side):
            texts = {key: side.get(paragraph, "") for key, side in sides.items()}
            if texts["de_before"] == texts["de_after"] and texts["fr_before"] == texts["fr_after"]:
                continue
            had, has = texts["de_before"] or texts["fr_before"], texts["de_after"] or texts["fr_after"]
            kind: ChangeKind = "changed" if had and has else "added" if has else "removed"
            changes.append(ParagraphChange(article=number, paragraph=paragraph, kind=kind, **texts))
    return changes


def acts_named(text: str) -> list[str]:
    """The watched acts that a text names by abbreviation or by title (German)."""
    return [act for act, name_re in NAME_RES.items() if name_re.search(text)]


def odata_date(value: str) -> date:
    """'/Date(1749686400000)/' → 2025-06-12."""
    match = ODATA_DATE_RE.match(value)
    if match is None:
        raise ValueError(f"Not an OData date: {value}")
    return datetime.fromtimestamp(int(match[1]) / 1000, UTC).date()


@dataclass
class Refresh:
    """One refresh of the law watch. It counts its requests, so a run can show that it downloaded nothing new."""

    engine: Engine
    fetch: Fetch = fetch_politely
    today: date = field(default_factory=date.today)
    queries: int = 0
    downloads: int = 0

    def run(self) -> None:
        listed = self.list_versions()
        for act in ACTS:
            if act.key in WATCHED_ACTS:
                self.update_act(act, listed.get(act.key, {}))
        items = self.list_business()
        with Session(self.engine) as session, session.begin():
            session.execute(delete(schema.ParliamentItem))
            session.add_all(items)
            session.add(schema.LawCheck(at=datetime.now(UTC), queries=self.queries, downloads=self.downloads))
        logger.info("Law watch: %s queries, %s downloads, %s business items", self.queries, self.downloads, len(items))

    def query(self, url: str, accept: str) -> dict:
        self.queries += 1
        return json.loads(self.fetch(url, accept))

    def download(self, url: str) -> bytes:
        self.downloads += 1
        return self.fetch(url, None)

    def list_versions(self) -> dict[str, dict[date, dict[str, str]]]:
        """Act → version date → language → URL of the XML, for every version that Fedlex lists in German and French."""
        by_eli = {act.eli: act.key for act in ACTS if act.key in WATCHED_ACTS}
        query = VERSIONS.format(acts=" ".join(f"<{eli}>" for eli in by_eli))
        url = f"{SPARQL_URL}?{urllib.parse.urlencode({'query': query})}"
        found: dict[str, dict[date, dict[str, str]]] = {}
        languages = {code: language for language, code in LANGUAGES.items()}
        for row in self.query(url, "application/sparql-results+json")["results"]["bindings"]:
            language = languages.get(row["language"]["value"].removeprefix(LANGUAGE_URI))
            if language:
                version = date.fromisoformat(row["date"]["value"])
                found.setdefault(by_eli[row["act"]["value"]], {}).setdefault(version, {})[language] = row["file"][
                    "value"
                ]
        return {act: {v: files for v, files in versions.items() if len(files) == 2} for act, versions in found.items()}

    def update_act(self, act: Act, listed: dict[date, dict[str, str]]) -> None:
        """Download the versions that are new, and write the changes of each version next to a new one."""
        start = self.today - timedelta(days=HISTORY_DAYS)
        older = [version for version in sorted(listed) if version <= start]
        watched = older[-1:] + [version for version in sorted(listed) if version > start]
        with Session(self.engine) as session:
            stored = set(session.scalars(select(schema.LawVersion.version).where(schema.LawVersion.act == act.key)))
        new = [version for version in watched if version not in stored]
        for version in new:
            de, fr = (self.download(listed[version][language]) for language in LANGUAGES)
            title_de, title_fr, articles = parse_version(de, fr)
            with Session(self.engine) as session, session.begin():
                session.add(
                    schema.LawVersion(
                        act=act.key,
                        version=version,
                        title_de=title_de,
                        title_fr=title_fr,
                        articles={n: a.model_dump() for n, a in articles.items()},
                        fetched_at=datetime.now(UTC),
                    )
                )
        for before, after in pairwise(watched):
            if before in new or after in new:
                self.write_changes(act.key, before, after)

    def write_changes(self, act: str, before: date, after: date) -> None:
        with Session(self.engine) as session, session.begin():
            versions = {
                v.version: {n: VersionArticle.model_validate(a) for n, a in v.articles.items()}
                for v in session.scalars(
                    select(schema.LawVersion).where(
                        schema.LawVersion.act == act, schema.LawVersion.version.in_((before, after))
                    )
                )
            }
            session.execute(
                delete(schema.LawChange).where(schema.LawChange.act == act, schema.LawChange.version == after)
            )
            session.add_all(
                schema.LawChange(act=act, version=after, **change.model_dump())
                for change in diff_versions(versions[before], versions[after])
            )

    def list_business(self) -> list[schema.ParliamentItem]:
        """The open business of the last HISTORY_DAYS that names a watched act, with its French title and status."""
        start = (self.today - timedelta(days=HISTORY_DAYS)).isoformat()
        words = " or ".join(f"substringof('{w}', {f})" for w in SEARCH_WORDS for f in ("Title", "SubmittedText"))
        kinds = " or ".join(f"BusinessType eq {kind}" for kind in KINDS)
        rows = self.odata(
            f"Language eq 'DE' and SubmissionDate ge datetime'{start}T00:00:00' and BusinessStatus ne {DONE_STATUS}"
            f" and ({kinds}) and ({words})",
            "ID,BusinessShortNumber,BusinessType,Title,SubmittedText,BusinessStatusText,SubmissionDate",
        )
        named = {
            row["ID"]: (row, acts) for row in rows if (acts := acts_named(f"{row['Title']} {row['SubmittedText']}"))
        }
        french = {}
        for ids in (list(named)[i : i + 40] for i in range(0, len(named), 40)):
            either = " or ".join(f"ID eq {business}" for business in ids)
            french |= {
                row["ID"]: row for row in self.odata(f"Language eq 'FR' and ({either})", "ID,Title,BusinessStatusText")
            }
        return [
            schema.ParliamentItem(
                id=business,
                number=row["BusinessShortNumber"],
                kind=KINDS[row["BusinessType"]],
                title_de=row["Title"].strip(),
                title_fr=french.get(business, row)["Title"].strip(),
                status_de=row["BusinessStatusText"],
                status_fr=french.get(business, row)["BusinessStatusText"],
                submitted=odata_date(row["SubmissionDate"]),
                acts=acts,
            )
            for business, (row, acts) in named.items()
        ]

    def odata(self, filter_: str, select_: str) -> list[dict]:
        """Every row of the Business entity that matches the filter, page by page."""
        rows: list[dict] = []
        while True:
            params = {"$filter": filter_, "$select": select_, "$top": PAGE, "$skip": len(rows), "$format": "json"}
            page = self.query(f"{ODATA_URL}?{urllib.parse.urlencode(params)}", "application/json")["d"]
            page = page["results"] if isinstance(page, dict) else page
            rows += page
            if len(page) < PAGE:
                return rows


def refresh_daily(engine: Engine, stop: threading.Event) -> None:
    """Refresh now and then every REFRESH_HOURS until `stop` is set. A failed refresh waits for the next one."""
    while True:
        try:
            Refresh(engine).run()
        except Exception:
            logger.exception("The law watch refresh failed")
        if stop.wait(REFRESH_HOURS * 3600):
            return


def fedlex_url(act: str, version: date, language: str, article: str | None = None) -> str:
    """The version of the act on the Fedlex website, at the article when one is given ("67b" → #art_67_b)."""
    eli = next(a.eli for a in ACTS if a.key == act).replace("fedlex.data.admin.ch", "www.fedlex.admin.ch")
    url = f"{eli}/{version:%Y%m%d}/{language}"
    if article and (match := ARTICLE_RE.match(article)):
        url += f"#art_{match[1]}" + (f"_{match[2]}" if match[2] else "")
    return url


def business_url(business: int, language: str) -> str:
    return BUSINESS_URL.format(language=language, id=business)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    upgrade(database_url())
    Refresh(engine()).run()


if __name__ == "__main__":
    main()

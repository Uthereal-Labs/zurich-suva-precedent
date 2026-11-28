"""Official law text from Fedlex: the consolidated acts in German and French, aligned article by article.

DETAILS >>>
Fedlex publishes each consolidated act as Akoma Ntoso XML. The structure IDs (eId "art_6/para_2") are the same in
every language, so the German and the French paragraph of a provision are joined by eId, without a model. Footnotes
(authorialNote) are not part of the provision and are dropped. Each row keeps the version date of the consolidation.

Usage: python -m suva.terminology.laws data/terminology
"""

import argparse
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from suva.crawl import http_request
from suva.terminology.acts import ACTS, Act, NormRef

SPARQL_URL: Final = "https://fedlex.data.admin.ch/sparqlendpoint"
LANGUAGES: Final = {"de": "DEU", "fr": "FRA"}
AKN: Final = "{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}"
# Elements that start a new line of text (list items, sentences); inline markup (b, sup, ref) joins without a space.
BLOCKS: Final = frozenset(
    f"{AKN}{tag}" for tag in ("p", "br", "item", "listIntroduction", "blockList", "num", "content")
)
# The list items of a paragraph: "… genügen: a. Das Verfahren … b. Die Beschwerde …"; "al. 2" is not an item.
LETTER_RE: Final = re.compile(r"\s(?=[a-z]{1,2}(?:bis|ter|quater)?\.\s+[^\d\s])")
MAX_CITED_CHARS: Final = 2500  # 99 % of the articles fit completely
NEWEST_XML: Final = """\
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
SELECT ?date ?file WHERE {{
  ?consolidation jolux:isMemberOf <{eli}> ; jolux:dateApplicability ?date ;
    jolux:isRealizedBy ?expression .
  ?expression jolux:language <http://publications.europa.eu/resource/authority/language/{language}> ;
    jolux:isEmbodiedBy ?manifestation .
  ?manifestation jolux:isExemplifiedBy ?file .
  FILTER(?date <= "{today}"^^<http://www.w3.org/2001/XMLSchema#date> && CONTAINS(STR(?file), "/xml/"))
}} ORDER BY DESC(?date) LIMIT 1"""


class LawSide(BaseModel):
    heading: str
    paragraphs: dict[str, str]  # paragraph number ("2", "1bis", "" when the article has none) → text

    def cited(self, ref: NormRef) -> str:
        """The text that a citation names: the cited paragraphs, else the whole article; for a cited letter, the
        introduction of the paragraph and that letter ("Art. 61 lit. i ATSG"). At most MAX_CITED_CHARS."""
        paragraphs = [self.paragraphs.get(n, "") for n in ref.paragraphs] or list(self.paragraphs.values())
        texts = []
        for paragraph in paragraphs:
            items = LETTER_RE.split(paragraph)
            letter = next((item for item in items[1:] if ref.letter and item.startswith(f"{ref.letter}. ")), None)
            texts.append(f"{items[0]} {letter}" if letter else paragraph)
        return " ".join(texts)[:MAX_CITED_CHARS]


class LawArticle(BaseModel):
    act: str
    article: str  # "6", "6a"
    version: str
    de: LawSide
    fr: LawSide


def text(element: ET.Element | None) -> str:
    """The text of an element without its footnotes, with single spaces; empty for a missing element."""
    if element is None:
        return ""
    parts = [element.text or ""]
    for child in element:
        if child.tag != f"{AKN}authorialNote":
            parts.append(f" {text(child)} " if child.tag in BLOCKS else text(child))
        parts.append(child.tail or "")
    return " ".join("".join(parts).split())


def parse_articles(xml: bytes) -> dict[str, LawSide]:
    """Article number ("6a") → heading and paragraphs, for every article of one language version."""
    articles = {}
    for article in ET.fromstring(xml).iter(f"{AKN}article"):
        number = text(article.find(f"{AKN}num")).removeprefix("Art.").strip().replace(" ", "")
        paragraphs = {
            text(p.find(f"{AKN}num")).replace(" ", ""): text(p.find(f"{AKN}content"))
            for p in article.findall(f"{AKN}paragraph")
            if p.find(f"{AKN}content") is not None
        }
        if not paragraphs and (content := article.find(f".//{AKN}content")) is not None:
            paragraphs = {"": text(content)}
        articles[number] = LawSide(heading=text(article.find(f"{AKN}heading")), paragraphs=paragraphs)
    return articles


def fetch_act(act: Act, language: str, cache: Path) -> tuple[str, bytes]:
    """The newest consolidated XML of an act in one language, cached on disk by version date."""
    query = NEWEST_XML.format(eli=act.eli, language=LANGUAGES[language], today=date.today().isoformat())
    url = f"{SPARQL_URL}?{urllib.parse.urlencode({'query': query})}"
    binding = json.loads(http_request(url, accept="application/sparql-results+json"))["results"]["bindings"][0]
    version, file = binding["date"]["value"], binding["file"]["value"]
    path = cache / f"{act.sr}-{version}-{language}.xml"
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        path.write_bytes(http_request(file))
    return version, path.read_bytes()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    rows = []
    for act in ACTS:
        (version, de), (_, fr) = (fetch_act(act, language, args.out / "fedlex") for language in LANGUAGES)
        sides = parse_articles(de), parse_articles(fr)
        rows += [
            LawArticle(act=act.key, article=number, version=version, de=sides[0][number], fr=sides[1][number])
            for number in sides[0]
            if number in sides[1]
        ]
        print(f"{act.key}: {len(sides[0])} articles (de), {len(sides[1])} (fr), version {version}")
    with (args.out / "laws.jsonl").open("w", encoding="utf-8") as out:
        out.writelines(row.model_dump_json() + "\n" for row in rows)
    print(f"{len(rows)} articles in {args.out / 'laws.jsonl'}")


if __name__ == "__main__":
    main()

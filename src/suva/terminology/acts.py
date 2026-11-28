"""Federal acts that the summaries cite, and the parser for norm citations in German, French and Italian.

DETAILS >>>
A citation names the act by its abbreviation in the language of the ruling ("Art. 6 Abs. 2 UVG", "art. 6 al. 2
LAA", "art. 6 cpv. 2 LAINF"). The parser maps every abbreviation to one act, so the German and the French side of a
norm meet in the term base. The Fedlex ELI identifies the consolidated act (suva.terminology.laws).
"""

import re
from dataclasses import dataclass
from typing import Final

from pydantic import BaseModel


@dataclass(frozen=True)
class Act:
    key: str
    sr: str
    eli: str
    abbreviations: dict[str, str]  # language → abbreviation


ACTS: Final = (
    Act(
        "UVG",
        "832.20",
        "https://fedlex.data.admin.ch/eli/cc/1982/1676_1676_1676",
        {"de": "UVG", "fr": "LAA", "it": "LAINF"},
    ),
    Act(
        "UVV",
        "832.202",
        "https://fedlex.data.admin.ch/eli/cc/1983/38_38_38",
        {"de": "UVV", "fr": "OLAA", "it": "OAINF"},
    ),
    Act("ATSG", "830.1", "https://fedlex.data.admin.ch/eli/cc/2002/510", {"de": "ATSG", "fr": "LPGA", "it": "LPGA"}),
    Act("ATSV", "830.11", "https://fedlex.data.admin.ch/eli/cc/2002/569", {"de": "ATSV", "fr": "OPGA", "it": "OPGA"}),
    Act(
        "IVG", "831.20", "https://fedlex.data.admin.ch/eli/cc/1959/827_857_845", {"de": "IVG", "fr": "LAI", "it": "LAI"}
    ),
    Act("IVV", "831.201", "https://fedlex.data.admin.ch/eli/cc/1961/29_29_29", {"de": "IVV", "fr": "RAI", "it": "OAI"}),
    Act("BGG", "173.110", "https://fedlex.data.admin.ch/eli/cc/2006/218", {"de": "BGG", "fr": "LTF", "it": "LTF"}),
    Act("BV", "101", "https://fedlex.data.admin.ch/eli/cc/1999/404", {"de": "BV", "fr": "Cst.", "it": "Cost."}),
)
BY_ABBREVIATION: Final = {
    abbreviation.rstrip(".").lower(): act for act in ACTS for abbreviation in act.abbreviations.values()
}

CITATION_WORDS: Final = {
    "de": ("Art.", "Abs.", "lit.", " und "),
    "fr": ("art.", "al.", "let.", " et "),
    "it": ("art.", "cpv.", "lett.", " e "),
}
NORM_RE: Final = re.compile(
    r"^\s*art\.?\s*(?P<article>\d+[a-z]{0,9})\b"
    r"(?:\s*(?:Abs\.|al\.|cpv\.)\s*(?P<paragraphs>\d+[a-z]{0,6}(?:\s*(?:,|und|et|e|-)\s*\d+[a-z]{0,6})*))?"
    r"(?:\s*(?:lit\.|let\.|lett\.|Bst\.)\s*(?P<letter>[a-z]{1,4}))?"
    r".*?\s(?P<act>[A-Za-zÄÖÜäöü]+\.?)\s*$",
    re.I,
)


class NormRef(BaseModel):
    """One norm citation, resolved to an act."""

    act: str
    article: str
    paragraphs: list[str]
    letter: str | None

    def cite(self, language: str) -> str:
        """The citation in the form that Suva's summaries use ("Art. 6 Abs. 2 UVG", "art. 6 al. 2 LAA")."""
        act = next(a for a in ACTS if a.key == self.act)
        article, paragraph, letter, conjunction = CITATION_WORDS[language]
        parts = [f"{article} {self.article}"]
        if self.paragraphs:
            parts.append(f"{paragraph} {conjunction.join(self.paragraphs)}")
        if self.letter:
            parts.append(f"{letter} {self.letter}")
        return " ".join([*parts, act.abbreviations[language]])


def normalize(term: str) -> str:
    """Lower case with one apostrophe (U+2019 becomes an ASCII apostrophe)."""
    return term.lower().replace("\u2019", "'")


def parse_norm(citation: str) -> NormRef | None:
    """Resolve a citation to an act of ACTS; None for other acts or other shapes."""
    match = NORM_RE.match(citation)
    if not match or (act := BY_ABBREVIATION.get(match["act"].rstrip(".").lower())) is None:
        return None
    paragraphs = re.findall(r"\d+[a-z]{0,6}", match["paragraphs"] or "")
    return NormRef(act=act.key, article=match["article"].lower(), paragraphs=paragraphs, letter=match["letter"])

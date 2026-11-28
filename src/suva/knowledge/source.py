"""Source preparation: split a ruling into sections and numbered paragraphs, without a model.

DETAILS >>>
The crawl keeps each `div.para` of a ruling as one line of `Ruling.text`. A consideration number stands either on
its own line ("4.", "5.5.") before its paragraphs or at the start of the paragraph ("4.1. Gemäss Art. …"); facts use
letters ("A.", "B.a."). The number applies to the following paragraphs until the next number. Paragraph IDs
("p12") are stable for one text, so extraction quotes and dispositions point to them.
"""

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from suva.rulings import OPERATIVE_INTRO_MAX, OPERATIVE_RE

FACTS_RE: Final = re.compile(r"^(Sachverhalt|Faits|Fatti|In fatto)\s*:?$", re.I)
# Also the combined headings of short decisions: "Considérant en fait et en droit :", "in Erwägung, dass".
CONSIDERATIONS_RE: Final = re.compile(
    r"^(in )?(Erwägung(en)?|Considérants?|En droit|Considerando|Diritto|In diritto|Ritenuto)\b[^.]{0,60}?:?$", re.I
)
BARE_NUMBER_RE: Final = re.compile(r"^(\d+(?:\.\d+)*|[A-Z](?:\.[a-z]+)?)\.?$")
LEADING_NUMBER_RE: Final = re.compile(r"^(\d+(?:\.\d+)*|[A-Z](?:\.[a-z]+)?)\.\s+(?=\S)")


class Section(StrEnum):
    HEADER = "header"
    FACTS = "facts"
    CONSIDERATIONS = "considerations"
    OPERATIVE = "operative"


@dataclass(frozen=True)
class Paragraph:
    id: str
    section: Section
    number: str
    """Consideration number ("4.1") or fact letter ("A.a"); empty when the section has none yet."""
    text: str

    @property
    def reference(self) -> str:
        """Citation form used in summaries: "E. 4.1" for considerations."""
        return f"E. {self.number}" if self.section is Section.CONSIDERATIONS and self.number else self.number


def split_ruling(text: str) -> list[Paragraph]:
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    operative_start = max(
        (i for i, line in enumerate(lines) if len(line) <= OPERATIVE_INTRO_MAX and OPERATIVE_RE.search(line)),
        default=len(lines),
    )
    paragraphs: list[Paragraph] = []
    section, number = Section.HEADER, ""
    for i, line in enumerate(lines):
        if i == operative_start:
            section, number = Section.OPERATIVE, ""
        elif section is not Section.OPERATIVE and FACTS_RE.match(line):
            section, number = Section.FACTS, ""
            continue
        elif section is not Section.OPERATIVE and CONSIDERATIONS_RE.match(line):
            section, number = Section.CONSIDERATIONS, ""
            continue
        if section is not Section.HEADER:
            if bare := BARE_NUMBER_RE.match(line):
                number = bare[1]
                continue
            if leading := LEADING_NUMBER_RE.match(line):
                number, line = leading[1], line[leading.end() :]
        paragraphs.append(Paragraph(f"p{len(paragraphs) + 1}", section, number, line))
    return paragraphs

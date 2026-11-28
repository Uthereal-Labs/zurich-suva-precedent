"""Candidate filter without a model: the rulings that can be relevant to Suva.

DETAILS >>>
All 59 relevant rulings of 2025 Q4 and 2026 Q1 are in an accident or invalidity insurance area (docs/DOMAIN.md).
The filter keeps those areas, and also any ruling in which Suva is a party or the UVG/UVV is cited, so that an
accident question decided in another area is not lost.
"""

import re
from typing import Final

AREA_RE: Final = re.compile(r"Unfall|accident|infortun|Invalid|invalidit", re.I)
ACCIDENT_LAWS: Final = frozenset({"UVG", "UVV"})


def is_candidate(ruling: dict) -> bool:
    return bool(AREA_RE.search(ruling["area"]) or ruling["suva_party"] or ACCIDENT_LAWS & set(ruling["laws_cited"]))

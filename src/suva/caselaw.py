"""Detect when a ruling changes, specifies or confirms existing case law.

DETAILS >>>
The signals come from the wording of the considerations, the BGE star of the legal area, the movement check against
earlier case law (suva.graph.movement) and, when the extraction exists, the novelty of the Knowledge objects. A
ruling that discusses a "Praxisänderung" and refuses it confirms the case law: the court names the conditions for a
change and finds them unmet. The movement check, when it ran, names the consideration, the precedents and what the
ruling does to them; it adds words to a signal, never a signal. The wording signals need the ruling
text, so `make db-load` stores them with the ruling; the other signals are added when the API reads the ruling.
"""

import re
from typing import Final, Literal

from pydantic import BaseModel

from suva.graph.movement import HoldingVerdict
from suva.knowledge.source import Paragraph, Section

SignalKind = Literal["change", "specify", "confirm", "leading"]
SignalSource = Literal["wording", "bge", "movement", "knowledge"]
ALERT: Final[frozenset[SignalKind]] = frozenset({"change", "specify"})
"""A ruling with one of these signals moves case law: it raises an alert. A BGE mark alone ("leading") does not."""
ORDER: Final[tuple[SignalKind, ...]] = ("change", "specify", "leading", "confirm")
"""The strongest signal first."""
MOVES: Final = ("departs", "decides_open_point", "new_question", "refines")
"""The verdicts of the movement check that move case law, the strongest first."""
NEW: Final = ("changed", "new")
"""The novelty of the Knowledge objects that may move case law."""
QUOTE_MAX: Final = 320
NEGATION_WINDOW: Final = 160

PATTERNS: Final[dict[SignalKind, re.Pattern[str]]] = {
    "change": re.compile(
        r"Praxisänderung|Änderung der (?:bisherigen )?(?:Recht)?sprechung"
        r"|an der bisherigen (?:Recht)?sprechung (?:kann|ist) nicht (?:länger|mehr) festzuhalten"
        r"|changement de jurisprudence|modifi(?:er|e|ant) (?:sa|la) jurisprudence"
        r"|cambiamento di giurisprudenza|modifica(?:re)? la (?:propria )?giurisprudenza"
    ),
    "specify": re.compile(
        r"präzisiert (?:das Bundesgericht )?(?:seine|die) (?:bisherige )?(?:Recht)?sprechung"
        r"|(?:Recht)?sprechung (?:ist|wird|wurde) (?:\w+ ){0,3}präzisiert|(?:Recht)?sprechung (?:\w+ ){0,3}zu präzisieren"
        r"|préciser? (?:sa|la) jurisprudence|précisant sa jurisprudence|precisa(?:re)? la (?:propria |sua )?giurisprudenza"
    ),
    "confirm": re.compile(
        r"an der (?:bisherigen )?(?:Recht)?sprechung (?:ist )?fest(?:zu)?halten"
        r"|hält (?:das Bundesgericht )?an (?:seiner|der) (?:bisherigen )?(?:Recht)?sprechung fest"
        r"|confirm(?:e|er) (?:sa|la) jurisprudence|maint(?:ient|enir) (?:sa|la) jurisprudence"
        r"|conferma(?:re)? la (?:propria )?giurisprudenza"
    ),
}
REFUSED_RE: Final = re.compile(
    r"\b(?:kein\w*|nicht|ohne|Voraussetzungen|Gründe|pas|non|aucun\w*|conditions|motifs|né|presupposti)\b", re.I
)
SENTENCE_END_RE: Final = re.compile(r"(?<=[.;])\s+(?=[A-ZÄÖÜÉÈ«(])")


class Signal(BaseModel):
    """One sign that the ruling moves case law, with the words of the court when there are any."""

    kind: SignalKind
    reference: str = ""  # the consideration, for example "E. 4.2"
    quote: str = ""  # the words of the court; for the source "movement", the words of the movement check
    precedents: list[str] = []  # the earlier rulings at the consideration, from the movement check
    source: SignalSource = "wording"


def sentence_at(text: str, start: int, end: int) -> str:
    """The sentence around a match, cut to QUOTE_MAX."""
    bounds = [m.end() for m in SENTENCE_END_RE.finditer(text)]
    first = max((b for b in bounds if b <= start), default=0)
    last = min((b for b in bounds if b > end), default=len(text))
    sentence = text[first:last].strip()
    return sentence if len(sentence) <= QUOTE_MAX else f"{sentence[: QUOTE_MAX - 1].rstrip()}…"


def wording_signals(paragraphs: list[Paragraph]) -> list[Signal]:
    """The first match of each kind in the considerations. A change that the court refuses is a confirmation."""
    found: dict[SignalKind, Signal] = {}
    for paragraph in paragraphs:
        if paragraph.section != Section.CONSIDERATIONS:
            continue
        for kind, pattern in PATTERNS.items():
            for match in pattern.finditer(paragraph.text):
                around = paragraph.text[max(0, match.start() - NEGATION_WINDOW) : match.end() + NEGATION_WINDOW]
                actual: SignalKind = "confirm" if kind == "change" and REFUSED_RE.search(around) else kind
                if kind == "specify" and REFUSED_RE.search(paragraph.text[max(0, match.start() - 60) : match.start()]):
                    continue
                found.setdefault(
                    actual,
                    Signal(
                        kind=actual,
                        reference=paragraph.reference,
                        quote=sentence_at(paragraph.text, match.start(), match.end()),
                    ),
                )
    return list(found.values())


def signals_of(
    wording: list[Signal], area: str, novelty: str | None, movement: list[HoldingVerdict] | None
) -> list[Signal]:
    """All signals of a ruling, the strongest first: the stored wording signals with the precedents at their
    consideration, the BGE star and the novelty of the Knowledge objects. The movement check gives the words of a
    change that the Knowledge objects find: the consideration, the explanation and the precedents of its strongest
    verdict that moves case law. It does not add or remove a signal."""
    signals = [
        signal.model_copy(update={"precedents": precedents_at(signal.reference, movement or [])}) for signal in wording
    ]
    if "*" in area:
        signals.append(Signal(kind="leading", source="bge"))
    # The Knowledge objects rate many rulings "specified"; only the court's own wording raises that signal.
    if novelty in NEW and not any(s.kind == "change" for s in signals):
        moves = sorted((h for h in movement or [] if h.verdict in MOVES), key=lambda h: MOVES.index(h.verdict))
        signals.append(
            Signal(
                kind="change",
                reference=moves[0].reference,
                quote=moves[0].explanation,
                precedents=moves[0].precedents,
                source="movement",
            )
            if moves
            else Signal(kind="change", source="knowledge")
        )
    return sorted(signals, key=lambda signal: ORDER.index(signal.kind))


def precedents_at(reference: str, movement: list[HoldingVerdict]) -> list[str]:
    """The precedents of the movement check at a consideration and its parts ("E. 5" holds "E. 5.3")."""
    found = [p for h in movement if reference and (h.reference + ".").startswith(reference + ".") for p in h.precedents]
    return list(dict.fromkeys(found))

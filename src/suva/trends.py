"""Case-law trends over the whole corpus: Suva's results, growing topics, rejected medical evidence, reversals.

DETAILS >>>
Only rulings of accident and invalidity insurance count (`suva.candidates.is_candidate`), except the monthly
volume, which counts every ruling because the experts screen every ruling. A ruling decided on the merits has the
outcome dismissed, partly allowed or allowed. When the Federal Supreme Court allows an appeal, it reverses the
lower court, at least in part. Suva wins when the court decides in its favour, as appellant or as respondent.
`topic_of` and `evidence_of` read the ruling text, so `make db-load` stores their results with the ruling;
`build_trends` reads only those stored fields.
"""

import re
from collections import Counter, defaultdict
from typing import Final, Literal, get_args

from pydantic import BaseModel

from suva.candidates import is_candidate

Topic = Literal[
    "causality",
    "pension",
    "integrity",
    "evidence",
    "allowance",
    "revision",
    "psychic",
    "overcompensation",
    "integration",
    "procedure",
    "disease",
    "earnings",
    "closure",
    "other",
]
ReportKind = Literal["polydisciplinary", "internal", "expert", "treating", "other"]
Result = Literal["win", "partial", "loss"]

MERITS: Final = ("dismissed", "partly_allowed", "allowed")
MIN_COURT: Final = 5
"""A court needs this many rulings on the merits before the reversal watch ranks it."""
CONTEXT: Final = 260

TOPICS: Final[dict[Topic, list[str]]] = {
    "causality": [
        "kausal",
        "décès causé",
        "causé par",
        "adäquanz",
        "causalité",
        "causalità",
        "nesso causale",
        "rückfall",
        "rechute",
        "ricaduta",
    ],
    "pension": [
        "invalidenrente",
        "invalideneinkommen",
        "einkommensvergleich",
        "tabellenlohn",
        "rente d'invalidité",
        "revenu d'invalide",
        "comparaison des revenus",
        "rendita d'invalidità",
        "confronto dei redditi",
        "invaliditätsgrad",
    ],
    "integrity": ["integritätsentschädigung", "atteinte à l'intégrité", "menomazione dell'integrità"],
    "evidence": ["gutachten", "beweiswert", "expertise", "valeur probante", "perizia", "abklärung", "instruction"],
    "allowance": ["taggeld", "indemnités journalières", "indennità giornaliere", "arbeitsunfähigkeit"],
    "revision": [
        "revision",
        "wiedererwägung",
        "rückforderung",
        "rückerstattung",
        "révision",
        "restitution",
        "revisione",
    ],
    "psychic": ["psychisch", "schmerzstörung", "psychique", "psichic", "dépress"],
    "overcompensation": ["überentschädigung", "surindemnisation", "koordination", "sovraindennizzo"],
    "integration": [
        "eingliederung",
        "umschulung",
        "réadaptation",
        "reclassement",
        "integrazione",
        "berufliche massnahmen",
    ],
    "procedure": [
        "prozessvoraussetzung",
        "recevabilité",
        "eintreten",
        "rechtsverweigerung",
        "unentgeltlich",
        "frist",
        "procédure",
        "ricevibilità",
        "assistance judiciaire",
        "parteientschädigung",
        "procedura",
    ],
    "disease": ["berufskrankheit", "maladie professionnelle", "malattia professionale"],
    "earnings": ["versicherter verdienst", "gain assuré", "guadagno assicurato", "prämie", "prime"],
    "closure": ["fallabschluss", "status quo", "einstellung der leistungen", "au-delà du", "leistungseinstellung"],
}

CANTONS: Final[dict[str, str]] = {
    "basel-landschaft": "BL",
    "bâle-campagne": "BL",
    "basel-stadt": "BS",
    "bâle-ville": "BS",
    "appenzell ausserrhoden": "AR",
    "appenzell innerrhoden": "AI",
    "st. gallen": "SG",
    "saint-gall": "SG",
    "zürich": "ZH",
    "zurich": "ZH",
    "bern": "BE",
    "berne": "BE",
    "luzern": "LU",
    "lucerne": "LU",
    "uri": "UR",
    "schwyz": "SZ",
    "obwalden": "OW",
    "nidwalden": "NW",
    "glarus": "GL",
    "zug": "ZG",
    "freiburg": "FR",
    "fribourg": "FR",
    "solothurn": "SO",
    "soleure": "SO",
    "schaffhausen": "SH",
    "graubünden": "GR",
    "grisons": "GR",
    "grigioni": "GR",
    "aargau": "AG",
    "argovie": "AG",
    "thurgau": "TG",
    "thurgovie": "TG",
    "tessin": "TI",
    "ticino": "TI",
    "waadt": "VD",
    "vaud": "VD",
    "wallis": "VS",
    "valais": "VS",
    "neuenburg": "NE",
    "neuchâtel": "NE",
    "genf": "GE",
    "genève": "GE",
    "jura": "JU",
    "bundesverwaltungsgericht": "BVGer",
    "tribunal administratif fédéral": "BVGer",
    "tribunale amministrativo federale": "BVGer",
}
CANTON_RE: Final = re.compile("|".join(re.escape(name) for name in sorted(CANTONS, key=len, reverse=True)))

SUVA_RE: Final = re.compile(
    r"Suva|SUVA|\bCNA\b|INSAI|Schweizerische Unfallversicherungsanstalt|Caisse nationale suisse"
)
AGAINST_RE: Final = re.compile(r"\b(?:gegen|contre|contro)\b")

DISCUSSED_RE: Final = re.compile(r"Beweiswert|beweiskräftig|valeur probante|valore probatorio")
REJECTED_RE: Final = re.compile(
    r"(?:kein(?:en|e)? |nicht (?:den )?(?:vollen |ausreichenden |genügenden )?)Beweiswert|nicht beweiskräftig"
    r"|Beweiswert (?:\w+ ){0,4}(?:abgesprochen|verneint|abzusprechen)"
    r"|(?:pas|aucune|ni) (?:de |une |la )?(?:pleine )?valeur probante|valeur probante (?:\w+ ){0,4}(?:niée|déniée|insuffisante)"
    r"|dénuée? de (?:toute )?valeur probante|(?:non|nessun) (?:ha |hanno )?(?:pieno )?valore probatorio|privo di valore probatorio"
)
REPORT_KINDS: Final[list[tuple[ReportKind, re.Pattern[str]]]] = [
    (
        "polydisciplinary",
        re.compile(r"MEDAS|polydisziplinär|bidisziplinär|pluridisciplinaire|bidisciplinaire|polidisciplinare", re.I),
    ),
    (
        "internal",
        re.compile(r"\bRAD\b|\bSMR\b|Kreisarzt|versicherungsintern|médecin d'arrondissement|médecin-conseil|Suva-Arzt"),
    ),
    ("expert", re.compile(r"Gutacht|[Ee]xpertise|perizia|expert")),
    ("treating", re.compile(r"Hausarzt|behandelnd|médecin traitant|medico curante|Therapeut|thérapeute")),
]

DISPUTE_RE: Final = re.compile(
    r"(?:Streitig|Strittig|Umstritten) (?:ist|sind|war)|Streitgegenstand|(?:Est|Sont) litigieu|Le litige porte|"
    r"[ÈE] litigios|Oggetto del contendere|(?:Zu prüfen|Zu beurteilen) ist"
)
DISPUTE_LENGTH: Final = 400


class Tally(BaseModel):
    win: int
    partial: int
    loss: int


class TopicTally(Tally):
    topic: Topic


class CourtTally(Tally):
    court: str  # canton ("ZH"), "BVGer", or "unknown"


class MonthVolume(BaseModel):
    month: str  # "2026-04"
    rulings: int


class TopicGrowth(BaseModel):
    topic: Topic
    counts: list[int]  # rulings on the merits in each quarter of `Trends.quarters`


class ReportCount(BaseModel):
    kind: ReportKind
    count: int


class MedicalEvidence(BaseModel):
    """Per quarter: rulings on the merits, rulings that weigh a medical report, rulings that reject one."""

    merits: list[int]
    discussed: list[int]
    rejected: list[int]
    kinds: list[ReportCount]  # the kind of each rejected report, most frequent first


class Reversal(BaseModel):
    court: str
    merits: int
    allowed: int
    partly_allowed: int


class Trends(BaseModel):
    quarters: list[str]  # "2025 Q3", oldest first
    months: list[MonthVolume]
    suva_topics: list[TopicTally]
    suva_courts: list[CourtTally]
    topics: list[TopicGrowth]
    medical: MedicalEvidence
    reversal: list[Reversal]  # courts with at least MIN_COURT rulings on the merits, highest reversal rate first


def topic_of(ruling: dict) -> Topic:
    """The topic whose words occur most in the subject and in the court's statement of the dispute; else "other"."""
    dispute = DISPUTE_RE.search(ruling["text"])
    stated = ruling["text"][dispute.start() : dispute.start() + DISPUTE_LENGTH] if dispute else ""
    subject = f"{ruling['subject']} {ruling['area']} {stated}".lower()
    hits = {topic: sum(word in subject for word in words) for topic, words in TOPICS.items()}
    best = max(hits, key=lambda topic: hits[topic])
    return best if hits[best] else "other"


def evidence_of(text: str) -> tuple[bool, ReportKind | None]:
    """Whether the court weighs a medical report, and the kind of report whose value as evidence it rejects."""
    if not DISCUSSED_RE.search(text):
        return False, None
    if not (rejected := REJECTED_RE.search(text)):
        return True, None
    around = text[max(0, rejected.start() - CONTEXT) : rejected.start() + CONTEXT]
    return True, next((kind for kind, pattern in REPORT_KINDS if pattern.search(around)), "other")


def court_of(ruling: dict) -> str:
    """The canton of the lower court ("ZH"), the Federal Administrative Court ("BVGer"), or ""."""
    match = CANTON_RE.search(ruling["lower_court"].lower())
    return CANTONS[match.group()] if match else ""


def suva_result(ruling: dict) -> Result | None:
    """Suva's result before the Federal Supreme Court, when Suva is a party and the court decided on the merits."""
    if not ruling["suva_party"] or ruling["outcome"] not in (*MERITS, "not_entered"):
        return None
    parties = ruling["parties"]
    suva, against = SUVA_RE.search(parties), AGAINST_RE.search(parties)
    if not suva:
        return None
    appellant = against is not None and suva.start() < against.start()
    outcome = ruling["outcome"]
    if outcome == "partly_allowed":
        return "partial"
    won = outcome == "allowed" if appellant else outcome in ("dismissed", "not_entered")
    return "win" if won else "loss"


def build_trends(rulings: list[dict]) -> Trends:
    """The trends of the corpus. Each ruling holds its fields without the text, plus `topic`, `evidence_weighed`
    and `evidence_rejected` (see the module docstring)."""
    quarters = sorted({ruling["quarter"] for ruling in rulings})
    months: Counter[str] = Counter(ruling["decided"][:7] for ruling in rulings)
    by_topic: defaultdict[Topic, Counter[str]] = defaultdict(Counter)
    by_court: defaultdict[str, Counter[str]] = defaultdict(Counter)
    growth: defaultdict[Topic, Counter[str]] = defaultdict(Counter)
    reversal: defaultdict[str, Counter[str]] = defaultdict(Counter)
    merits_by_quarter: Counter[str] = Counter()
    discussed: Counter[str] = Counter()
    rejected: Counter[str] = Counter()
    kinds: Counter[ReportKind] = Counter()
    for ruling in filter(is_candidate, rulings):
        topic, court, quarter = ruling["topic"], court_of(ruling), ruling["quarter"]
        if result := suva_result(ruling):
            by_topic[topic][result] += 1
            by_court[court or "unknown"][result] += 1
        if ruling["outcome"] not in MERITS:
            continue
        growth[topic][quarter] += 1
        merits_by_quarter[quarter] += 1
        if court:
            reversal[court]["merits"] += 1
            reversal[court][ruling["outcome"]] += 1
        if ruling["evidence_weighed"]:
            discussed[quarter] += 1
            if kind := ruling["evidence_rejected"]:
                rejected[quarter] += 1
                kinds[kind] += 1
    ranked = sorted(
        reversal.items(), key=lambda item: -(item[1]["allowed"] + item[1]["partly_allowed"]) / item[1]["merits"]
    )
    return Trends(
        quarters=quarters,
        months=[MonthVolume(month=month, rulings=count) for month, count in sorted(months.items())],
        suva_topics=[TopicTally(topic=topic, **tally(counts)) for topic, counts in by_topic.items()],
        suva_courts=[CourtTally(court=court, **tally(counts)) for court, counts in by_court.items()],
        topics=[TopicGrowth(topic=topic, counts=[counts[q] for q in quarters]) for topic, counts in growth.items()],
        medical=MedicalEvidence(
            merits=[merits_by_quarter[q] for q in quarters],
            discussed=[discussed[q] for q in quarters],
            rejected=[rejected[q] for q in quarters],
            kinds=[ReportCount(kind=kind, count=count) for kind, count in kinds.most_common()],
        ),
        reversal=[
            Reversal(
                court=court,
                merits=counts["merits"],
                allowed=counts["allowed"],
                partly_allowed=counts["partly_allowed"],
            )
            for court, counts in ranked
            if counts["merits"] >= MIN_COURT
        ],
    )


def tally(counts: Counter[str]) -> dict[str, int]:
    return {result: counts[result] for result in get_args(Result)}

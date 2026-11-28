"""Ruling dossier: the Knowledge objects of one ruling, reduced to what decides relevance for Suva.

DETAILS >>>
The dossier holds the `Ruling` ontology fields of docs/DOMAIN.md (branch, bench, procedure, BGE star, parties,
outcome) and the epistemic objects that carry the signal: legal questions, the contribution, and the rules of law
with their status and scope. Holdings (status specified, new or changed) and the principal rules come first; the
restated rules are listed after them, so a reader sees what the ruling adds before what it repeats.
"""

import re
from typing import Final, Literal

from pydantic import BaseModel

from suva.knowledge.source import split_ruling
from suva.shortlist import ACCIDENT_RE, INVALIDITY_RE, NO_MERITS, bench

SIMPLIFIED_RE: Final = re.compile(
    r"vereinfachten Verfahren|procédure simplifiée|procedura semplificata|Art\. 109 (Abs|al|cpv)", re.I
)
MAX_RESTATED: Final = 12


class RuleView(BaseModel):
    reference: str
    text: str
    status: str
    scope: str
    concepts: list[str]


class RulingDossier(BaseModel):
    case: str
    decided: str
    chamber: str
    language: str
    branch: Literal["accident", "invalidity", "other"]
    bench: int
    procedure: Literal["ordinary", "simplified", "single_judge"]
    decided_on_merits: bool
    bge_planned: bool
    suva_party: bool
    subject: str
    lower_court: str
    outcome: str
    legal_questions: list[str]
    contribution: str
    novelty: str
    transferability: str
    principal_rules: list[RuleView]
    other_holdings: list[RuleView]
    restated_rules: list[RuleView]


def build_dossier(ruling: dict, extraction: dict) -> RulingDossier:
    references = {p.id: {"reference": p.reference} for p in split_ruling(ruling["text"])}

    def view(claim: dict) -> RuleView:
        paragraph = next((references[q["paragraph"]] for q in claim["quotes"] if q["paragraph"] in references), {})
        return RuleView(
            reference=paragraph.get("reference", ""),
            text=claim["text"],
            status=claim["rule"]["status"],
            scope=claim["rule"]["scope"],
            concepts=claim["rule"]["concepts"],
        )

    rules = {c["id"]: c for c in extraction["claims"] if c["kind"] == "rule_of_law"}
    principal = [rules[i] for i in extraction["contribution"]["principal"] if i in rules]
    others = [c for i, c in rules.items() if i not in extraction["contribution"]["principal"]]
    size = bench(ruling)
    contribution = extraction["contribution"]
    return RulingDossier(
        case=ruling["case"],
        decided=ruling["decided"],
        chamber=ruling["chamber_name"],
        language=ruling["language"],
        branch="accident"
        if ACCIDENT_RE.search(ruling["area"])
        else "invalidity"
        if INVALIDITY_RE.search(ruling["area"])
        else "other",
        bench=size,
        procedure="single_judge" if size <= 1 else "simplified" if SIMPLIFIED_RE.search(ruling["text"]) else "ordinary",
        decided_on_merits=ruling["outcome"] not in NO_MERITS,
        bge_planned="*" in ruling["area"],
        suva_party=ruling["suva_party"],
        subject=ruling["subject"],
        lower_court=ruling["lower_court"],
        outcome=ruling["outcome"],
        legal_questions=[c["text"] for c in extraction["claims"] if c["kind"] == "legal_question"],
        contribution=contribution["summary"],
        novelty=contribution["novelty"],
        transferability=contribution["transferability"],
        principal_rules=[view(c) for c in principal],
        other_holdings=[view(c) for c in others if c["rule"]["status"] != "restated"],
        restated_rules=[view(c) for c in others if c["rule"]["status"] == "restated"][:MAX_RESTATED],
    )

"""Knowledge objects of a ruling: evidence dispositions, claims with exact quotes, relationships, contribution.

DETAILS >>>
The objects follow docs/DOMAIN.md. Paragraph IDs ("p12") come from suva.knowledge.source; claim IDs ("c1") are
local to one extraction. Quotes must be exact substrings of their paragraph (checked in suva.knowledge.quality),
so every claim stays traceable to the consideration ("E. 4.1") that states it.
"""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Disposition(StrEnum):
    LAW = "law"
    QUESTION = "question"
    APPLICATION = "application"
    EVIDENCE_APPRAISAL = "evidence_appraisal"
    PROCEDURE = "procedure"
    FACTS = "facts"


class ClaimKind(StrEnum):
    LEGAL_QUESTION = "legal_question"
    RULE_OF_LAW = "rule_of_law"
    APPLICATION = "application"
    FINDING = "finding"
    PROCEDURAL = "procedural"
    OUTCOME = "outcome"


class Force(StrEnum):
    REQUIREMENT = "requirement"
    PERMISSION = "permission"
    PROHIBITION = "prohibition"
    DEFINITION = "definition"
    TEST = "test"
    BURDEN = "burden"


class Status(StrEnum):
    """How the rule relates to earlier case law, ordered from routine to new."""

    RESTATED = "restated"
    SPECIFIED = "specified"
    NEW = "new"
    CHANGED = "changed"


class Scope(StrEnum):
    ACCIDENT = "accident"
    GENERAL_PART = "general_part"
    BRANCH_SPECIFIC = "branch_specific"
    PROCEDURE = "procedure"


class Transferability(StrEnum):
    DIRECT = "direct"
    GENERAL_PART = "general_part"
    INDIRECT = "indirect"
    NONE = "none"


class Predicate(StrEnum):
    ANSWERS = "answers"
    APPLIES = "applies"
    SUPPORTS = "supports"
    REFINES = "refines"
    DEPARTS_FROM = "departs_from"


class Quote(BaseModel):
    paragraph: str = Field(description="Paragraph ID, for example p35.")
    text: str = Field(description="Exact, contiguous wording from that paragraph, copied character by character.")


class Precedent(BaseModel):
    citation: str = Field(description="As cited, for example 'BGE 141 V 9 E. 2.3' or '8C_123/2024'.")
    relation: Literal["cites", "confirms", "specifies", "departs"]


class RuleMeaning(BaseModel):
    force: Force
    status: Status
    norms: list[str] = Field(
        description="Provisions the rule interprets, with German abbreviations: 'Art. 17 Abs. 1 ATSG'."
    )
    concepts: list[str] = Field(
        description="Legal concepts in German, for example 'Rentenrevision', 'versicherter Verdienst'."
    )
    scope: Scope
    precedents: list[Precedent] = Field(default_factory=list)


class Claim(BaseModel):
    id: str = Field(description="c1, c2, … in reading order.")
    kind: ClaimKind
    text: str = Field(description="The court's assertion as one self-contained sentence in the language of the ruling.")
    quotes: list[Quote] = Field(min_length=1)
    rule: RuleMeaning | None = Field(default=None, description="Required for rule_of_law, absent otherwise.")

    @model_validator(mode="after")
    def check_rule(self) -> "Claim":
        if (self.kind is ClaimKind.RULE_OF_LAW) != (self.rule is not None):
            raise ValueError("a rule_of_law claim needs `rule`; other claims must not have one")
        return self


class Relationship(BaseModel):
    source: str = Field(description="Claim ID.")
    predicate: Predicate
    target: str = Field(description="Claim ID.")


class Contribution(BaseModel):
    reason: str = Field(description="Two or three sentences: which rules the ruling adds to case law, and why.")
    principal: list[str] = Field(
        description="IDs of the principal rule_of_law claims; empty when the ruling adds none."
    )
    conditions: list[str] = Field(default_factory=list, description="Claim IDs of conditions of the principal rules.")
    exceptions: list[str] = Field(default_factory=list, description="Claim IDs of exceptions to the principal rules.")
    novelty: Status
    transferability: Transferability
    summary: str = Field(description="One sentence in the language of the ruling: what a lawyer must know.")


class ParagraphDisposition(BaseModel):
    paragraph: str
    disposition: Disposition


class Extraction(BaseModel):
    """All Knowledge objects of one ruling."""

    reason: str = Field(description="Brief scratchpad: the legal questions, and which considerations state law.")
    dispositions: list[ParagraphDisposition] = Field(description="One for every paragraph of the considerations.")
    claims: list[Claim]
    relationships: list[Relationship] = Field(default_factory=list)
    contribution: Contribution
    gaps: list[str] = Field(default_factory=list, description="Content of legal weight that no claim represents.")


class ParagraphInput(BaseModel):
    id: str
    section: str
    reference: str
    text: str


class ConsiderationInput(BaseModel):
    """One consideration (E. 4 with E. 4.1, 4.2, …) or the operative part, with the ruling's context."""

    case: str
    language: str
    subject: str
    lower_court: str
    consideration: str
    paragraphs: list[ParagraphInput]


class ConsiderationOutput(BaseModel):
    reason: str = Field(description="Brief scratchpad: what these paragraphs decide, and which hold beyond the case.")
    dispositions: list[ParagraphDisposition] = Field(description="One for every paragraph of the input.")
    claims: list[Claim]


class ClaimSummary(BaseModel):
    id: str
    kind: ClaimKind
    reference: str = Field(description="Consideration of the claim, for example E. 4.1.")
    text: str
    status: Status | None = None
    scope: Scope | None = None


class SynthesisInput(BaseModel):
    case: str
    language: str
    subject: str
    claims: list[ClaimSummary]


class SynthesisOutput(BaseModel):
    reason: str = Field(description="Brief scratchpad: the legal questions, the holdings, and how the claims connect.")
    relationships: list[Relationship]
    contribution: Contribution
    gaps: list[str] = Field(default_factory=list, description="Content of legal weight that no claim represents.")

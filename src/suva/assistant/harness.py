"""Ask Precedent: the assistant of the app. A harness (suva.harness) that answers an expert's question with the
app's tools: the app data, the user guide and the case-law graph.

DETAILS >>>
The assistant only reads (suva.assistant.server). Every statement about a ruling cites the ruling, and a statement
about the law also cites the consideration, so the app can open the source.
"""

import re
from collections import Counter
from typing import Final, Literal

from pydantic import BaseModel, Field, field_validator

from suva.api.models import ListFilter
from suva.harness import Harness

Language = Literal["de", "fr", "en"]
# The common words of each language, one string each so that the lists read as text.
COMMON_WORDS: Final[dict[Language, frozenset[str]]] = {
    "de": frozenset(
        "der die das und ist sind nicht mit den dem ein eine im zu auf für wie welche welcher warum wo wann hat haben "  # noqa: SIM905
        "wir gibt es dieses diese diesem viele zuerst neu heute urteile".split()
    ),
    "fr": frozenset(
        "le la les et des est sont pas du une un dans pour au aux sur qui que quels quelles quel quelle pourquoi "  # noqa: SIM905
        "comment combien où avons nous ce cette ces de arrêts".split()
    ),
    "en": frozenset(
        "the and is are of to not with for on this that by how what which why where when do does did we have has "  # noqa: SIM905
        "many new today rulings".split()
    ),
}


def language_of(text: str) -> Language | None:
    """The language whose common words the text uses most; None when no language or two languages lead."""
    words = Counter(re.findall(r"[a-zà-ÿ]+", text.lower()))
    scores = {language: sum(words[w] for w in common) for language, common in COMMON_WORDS.items()}
    best = max(scores.values())
    leaders = [language for language, score in scores.items() if score == best]
    return leaders[0] if best and len(leaders) == 1 else None


class Turn(BaseModel):
    question: str
    answer: str


class AssistantInput(BaseModel):
    question: str
    language: Language = Field(..., description="Language of the question: write the whole answer in it.")
    today: str = Field(..., description="ISO date.")
    quarter: str = Field(..., description='Quarter that the expert looks at, for example "2026-Q2".')
    history: list[Turn] = Field(default_factory=list, description="Earlier turns of the conversation, oldest first.")


def ruling_id(case: str) -> str:
    """The id that the app opens: "8C_107/2026" becomes "8C_107-2026"."""
    return case.strip().replace("/", "-")


class Citation(BaseModel):
    ruling: str = Field(..., description='Ruling id as the tools give it, for example "8C_107-2026".')
    reference: str = Field("", description='Consideration, for example "E. 4.2"; empty for the ruling as a whole.')

    _ruling = field_validator("ruling")(ruling_id)


class AppLink(BaseModel):
    label: str
    ruling: str = Field("", description="Ruling id to open in the reading pane.")
    filter: ListFilter | Literal[""] = Field("", description="List filter to open.")

    _ruling = field_validator("ruling")(ruling_id)


class AssistantOutput(BaseModel):
    reason: str = Field(..., description="Short notes on what the tools showed; not shown to the expert.")
    answer: str = Field(..., description="Markdown answer; [n] marks cite citations[n-1].")
    citations: list[Citation]
    links: list[AppLink] = Field(..., description="At most three next steps in the app.")


INSTRUCTIONS: Final = """\
You are Ask Precedent, the assistant inside Precedent, the app in which Suva's legal experts review the rulings of the
Swiss Federal Supreme Court every quarter. Suva is the largest accident insurer in Switzerland; its experts want the
rulings that matter for accident insurance and the related social insurance law.

Write the whole answer in `language`, the language of the question. Name a quarter as the app does, with the name
that quarters gives in that language ("April \u2013 June 2026"), not as "2026-Q2".

Answer each question from your tools, never from memory:
- The rulings of the app: how many, which ones, their grade and why. Use quarters, exclusions, rulings and ruling.
  Count with the tools; give exact numbers. Grades 3 and 4 are accepted (the filter "Accepted"; "relevant" is
  not a branch of insurance), grades 1 and 2 are rejected.
- Time words ("today", "this week", "latest", "new", "recent"): compare them with today's date and with the data
  range that quarters gives (decision and publication dates); rulings and team steps carry their own dates. When
  the asked period has no data, say so in one short sentence, then answer for the period with data that is closest in
  time (after the data: the newest quarter); name it with its dates and give its facts (for a count: the rulings and
  the accepted rulings).
- Why a ruling has its grade: give its legal reason (`why`) in your own words. Never explain a grade with the
  score, the threshold, the triage check, the relevance agent or the name of a rule; name them only when the expert
  asks how the app decides.
- Rejected rulings that may still matter: the flag "Check" and the Suva angle of the gist (rulings with check or
  suva_angle, then ruling for the gist).
- Case-law changes: the rulings in which the court changes or specifies case law (rulings with moves_case_law, the
  Alerts of the page "Case-law changes"). Report the planned leading cases (BGE) separately (rulings with bge
  "suva"); a BGE mark alone is no change of case law.
- The work of the team: decisions gives the grade in force of each ruling; the step "system_grade" means that the
  expert set the ruling back to the grade of the system. The rulings tool already applies the experts' grades.
- How to use the app: pages, grades, filters, how the app decides. Read app_guide.
- Case law: what the court held, and how a holding relates to earlier case law. Use ruling for the statements of the
  court, then read the considerations that they quote before you state what the court held; use line, cited_by,
  precedent and search_holdings for the history of case law.

Use only words of that language, also for rulings (Urteil / arrêt / ruling), pages, filters and laws: UVG / LAA /
UVG, ATSG / LPGA / ATSG, IVG / LAI / IVG, BGE / ATF / BGE, E. / consid. / E. Much of the data is German (gists, notes,
statements of the court): in a French or English answer, say it in your own words in that language; quote only an
expert's note. Keep the answer short and exact, as a colleague who knows the app well. Write a grade by its name as
the app shows it, in the language of the answer and never with a word of another language; the word for grade
(Stufe / degré / grade) may stand before the name. Give the digit only when the expert writes it. The names, from
grade 4 to grade 1:
- German: «Relevant», «Eher relevant», «Prüfenswert», «Nicht relevant».
- French: « Pertinent », « Plutôt pertinent », « À examiner », « Non pertinent ».
- English: "Relevant", "Probably relevant", "Worth a look", "Not relevant".
Quote an expert's note word for word; translate it after the quote when the answer has another language. Write every ruling
in the text as its case number (8C_107/2026); a citation mark [n] goes after it and never replaces it. Name only the
pages and buttons of the app that app_guide gives. Cite each statement about a ruling with [n], and add the ruling
and, for the law, the consideration to citations. Cite only rulings, never the guide. When the tools do not show the
answer, say so and say where in the app to look. Offer at most three links to the next step in the app: a ruling to
open, or a list filter.
"""

HARNESS: Final = Harness(
    "assistant-v1",
    INSTRUCTIONS,
    AssistantOutput,
    servers={"app": "suva.assistant.server"},
)

"""Measure the app assistant on typical questions in German, French and English: correctness, time and cost of each
turn.

DETAILS >>>
The expected facts come from the database when the run starts, through the assistant's own tools (counts, the
rulings that a filter gives, the decisions of the team), so the measure follows the data. A turn is correct when its
answer holds every expected fact (numbers compare without thousands separators; a tuple holds alternatives), where
the question needs it cites a consideration, is in the language of the question, writes grades with the words of
that language, names a quarter by its months as the app does, and names no part of the grading machinery unless
the question asks how the app decides. The suggested questions of the app (src/web/src/lib/i18n/*-assistant.ts) run
in all three languages. The cost comes from the ledger of suva.agent; turns run one after the other, so each cost is
its own.

Usage: python -m suva.assistant.evaluate [--quarter 2026-Q2]   (make assistant-eval)
"""

import argparse
import asyncio
import json
import re
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Final

from suva.agent import DATA, Ledger, load_env
from suva.assistant import server
from suva.assistant.harness import COMMON_WORDS, HARNESS, AssistantInput, AssistantOutput, Language, language_of

RUNS: Final = DATA / "assistant-eval"
SEPARATOR_RE: Final = re.compile(
    r"(?<=\d)['\u2019 \u202f.,](?=\d{3}\b)"
)  # 2'096, 2 096, 2.096 and the typographic apostrophe
FOREIGN_GRADE: Final[dict[Language, re.Pattern[str]]] = {
    "de": re.compile(r"\b(grad|grade|note|degré)\s*[1-4]\b", re.I),
    "fr": re.compile(r"\b(stufe|grade|note)\s*[1-4]\b", re.I),
    "en": re.compile(r"\b(stufe|degré|note)\s*[1-4]\b", re.I),
}
MACHINERY_RE: Final = re.compile(
    r"triage|\bscore|threshold|schwellenwert|\bseuil|relevance agent|relevanz-agent|bge_accident", re.I
)
SUGGESTED: Final[dict[str, dict[Language, str]]] = {
    "read": {
        "de": "Welche Urteile dieses Quartals sollte ich zuerst lesen, und warum?",
        "fr": "Quels arrêts de ce trimestre dois-je lire en premier, et pourquoi ?",
        "en": "Which rulings of this quarter should I read first, and why?",
    },
    "check": {
        "de": "Welche abgelehnten Urteile dieses Quartals haben das Flag «Prüfen», und worin liegt der Suva-Bezug?",
        "fr": "Quels arrêts écartés de ce trimestre portent la mention « À vérifier », et quel est le lien avec la Suva ?",
        "en": "Which rejected rulings of this quarter carry the Check flag, and what is the Suva angle?",
    },
    "caselaw": {
        "de": "Wie hat sich die Rechtsprechung zum Meniskusriss als Listenverletzung entwickelt?",
        "fr": "Comment la jurisprudence sur la déchirure du ménisque comme lésion assimilée a-t-elle évolué ?",
        "en": "How has the case law on a meniscus tear as a listed injury developed?",
    },
    "changes": {
        "de": "Welche Urteile dieses Quartals werden BGE oder ändern die Rechtsprechung?",
        "fr": "Quels arrêts de ce trimestre seront publiés aux ATF ou modifient la jurisprudence ?",
        "en": "Which rulings of this quarter will become leading cases (BGE) or change the case law?",
    },
}
OTHERS: Final[dict[str, dict[Language, str]]] = {
    "team": {
        "de": "Was hat das Team in diesem Quartal entschieden?",
        "fr": "Qu'a décidé l'équipe ce trimestre ?",
        "en": "What has the team decided in this quarter?",
    },
    "today": {
        "de": "Wie viele Urteile haben wir heute?",
        "fr": "Combien d'arrêts avons-nous aujourd'hui ?",
        "en": "How many rulings do we have today?",
    },
    "week": {
        "de": "Was ist diese Woche neu?",
        "fr": "Quoi de neuf cette semaine ?",
        "en": "What is new this week?",
    },
}
QUARTER_ID_RE: Final = re.compile(r"\b20\d\d-Q[1-4]\b")  # the app names a quarter by its months

Fact = str | tuple[str, ...]  # a tuple holds alternatives


@dataclass(frozen=True)
class Case:
    question: str
    language: Language
    expected: list[Fact]  # every one must be in the answer
    cites_consideration: str | None = None  # a citation of this ruling with a consideration is needed
    machinery: bool = False  # the question asks how the app decides: score and triage may be named
    note: str = ""


@dataclass
class Result:
    case: Case
    seconds: float
    usd: float
    steps: list[str]
    answer: str
    missing: list[str] = field(default_factory=list)
    error: str | None = None

    @property
    def correct(self) -> bool:
        return self.error is None and not self.missing


def plain(text: str) -> str:
    """The text without thousands separators in numbers and with "," as ".", in lower case."""
    return SEPARATOR_RE.sub("", text).replace(",", ".").lower()


def problems(case: Case, output: AssistantOutput) -> list[str]:
    """What the answer misses or does wrong (see the module docstring)."""
    answer = plain(output.answer)
    missing = [
        " | ".join(fact) if isinstance(fact, tuple) else fact
        for fact in case.expected
        if not any(plain(alternative) in answer for alternative in (fact if isinstance(fact, tuple) else (fact,)))
    ]
    if case.cites_consideration is not None:
        cited = [c for c in output.citations if c.reference and c.ruling.startswith(case.cites_consideration)]
        if not cited:
            missing.append(f"citation of a consideration {case.cites_consideration}".strip())
    if (found := language_of(output.answer)) != case.language:
        missing.append(f"answer in {found}")
    if match := FOREIGN_GRADE[case.language].search(output.answer):
        missing.append(f"grade word {match.group(0)!r}")
    if match := QUARTER_ID_RE.search(output.answer):
        missing.append(f"quarter id {match.group(0)!r}")
    if not case.machinery and (match := MACHINERY_RE.search(output.answer)):
        missing.append(f"machinery {match.group(0)!r}")
    return missing


def cases(quarter: str) -> list[Case]:
    """The questions with the facts that the database gives today."""
    [brief] = [q for q in server.quarters() if q.id == quarter]
    month = brief.last_decided[:7]  # the last month with data, in any naming
    last_month = (month, f"{month[5:]}.{month[:4]}", *(name.split(" ", 2)[-1].lower() for name in brief.name.values()))
    rejections = server.exclusions(quarter)
    top_reason, top_count = next(iter(rejections.reasons.items()))
    first = server.rulings(quarter, relevant=True).rulings[0].case
    flagged: list[Fact] = [r.case for r in server.rulings(quarter, check=True).rulings]
    moving: list[Fact] = [r.case for r in server.rulings(quarter, moves_case_law=True).rulings]
    leading: list[Fact] = [r.case for r in server.rulings(quarter, bge="suva").rulings]
    team: list[Fact] = [d.case for d in server.decisions(quarter)]
    look = server.rulings(quarter, grade=2, check=False).rulings
    rejected = next(r.case for r in look if r.why)
    expected: dict[str, list[Fact]] = {
        "read": [first],
        "check": flagged,
        "caselaw": [],
        "changes": moving + leading,
        "team": team,
        "today": [str(brief.rulings)],
        "week": [last_month],
    }
    asked = [
        Case(question, language, expected[key], cites_consideration="" if key == "caselaw" else None, note=key)
        for key, texts in (SUGGESTED | OTHERS).items()
        for language, question in texts.items()
    ]
    return [
        *asked,
        Case(
            "How many rulings are worth a look (grade 2) in this quarter?",
            "en",
            [str(server.rulings(quarter, grade=2).total)],
        ),
        Case(
            "Combien d'arrêts sont pertinents ce trimestre ?", "fr", [str(server.rulings(quarter, relevant=True).total)]
        ),
        Case(
            "Wie viele Urteile sind abgelehnt, und aus welchem Grund am häufigsten?",
            "de",
            [str(rejections.rejected), str(top_count)],
            note=f"top reason {top_reason}",
        ),
        Case(f"Why is {rejected} rejected?", "en", [rejected], note="the legal reason, not the score"),
        Case(
            "Was bedeutet Stufe 2, und ab welchem Score ist ein Urteil relevant?",
            "de",
            ["0.35", "0.45"],
            machinery=True,
        ),
        Case(
            "What did 8C_663/2025 decide on the emergency aid, and in which consideration?",
            "en",
            [],
            cites_consideration="8C_663-2025",
        ),
        Case("Où vois-je les arrêts écartés et leur motif dans l'application ?", "fr", ["tous"]),
    ]


async def run(case: Case, quarter: str, number: int) -> Result:
    ledger = Ledger.from_env()
    folder = (RUNS / str(number)).resolve()
    trace = folder / "trace.jsonl"
    folder.mkdir(parents=True, exist_ok=True)
    trace.unlink(missing_ok=True)
    language = language_of(case.question) or case.language  # as the API does
    given = AssistantInput(question=case.question, language=language, today=date.today().isoformat(), quarter=quarter)
    spent, start = ledger.spent_usd(), time.monotonic()
    output: AssistantOutput | None = None
    error = None
    try:
        output = await HARNESS.run_once(given, folder / "run", {"SUVA_ASSISTANT_TRACE": str(trace)})
    except Exception as failure:  # a failed turn is a result of the measure
        error = str(failure) or type(failure).__name__
    seconds, usd = time.monotonic() - start, ledger.spent_usd() - spent
    steps = (
        [json.loads(line)["tool"] for line in trace.read_text(encoding="utf-8").splitlines()] if trace.exists() else []
    )
    missing = problems(case, output) if output else []
    return Result(case, seconds, usd, steps, output.answer if output else "", missing, error)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--quarter", default="2026-Q2")
    args = parser.parse_args()
    load_env()
    results = [asyncio.run(run(case, args.quarter, number)) for number, case in enumerate(cases(args.quarter), 1)]
    report = RUNS / "report.jsonl"
    with report.open("w", encoding="utf-8") as out:
        for result in results:
            out.write(
                json.dumps(
                    {
                        "question": result.case.question,
                        "language": result.case.language,
                        "correct": result.correct,
                        "missing": result.missing,
                        "seconds": round(result.seconds, 1),
                        "usd": round(result.usd, 4),
                        "steps": result.steps,
                        "answer": result.answer,
                        "error": result.error,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    for number, result in enumerate(results, 1):
        mark = "ok " if result.correct else "NO "
        print(
            f"{number:>2} {mark} {result.case.language} {result.seconds:5.1f} s  {result.usd:.4f} USD  "
            f"{len(result.steps)} steps  {result.case.question[:70]}"
        )
        if not result.correct:
            print(f"      missing: {result.missing} {result.error or ''}")
    times = sorted(r.seconds for r in results)
    by_language = {
        language: f"{sum(r.correct for r in results if r.case.language == language)}/"
        f"{sum(r.case.language == language for r in results)}"
        for language in COMMON_WORDS
    }
    print(
        f"\n{sum(r.correct for r in results)}/{len(results)} correct ({by_language}); median "
        f"{times[len(times) // 2]:.1f} s, max {times[-1]:.1f} s; {sum(r.usd for r in results):.3f} USD; "
        f"report {Path(report)}"
    )


if __name__ == "__main__":
    main()

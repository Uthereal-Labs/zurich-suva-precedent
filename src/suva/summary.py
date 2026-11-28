"""Summary writer: a German and a French summary of a ruling in Suva's style, built from its Knowledge objects.

DETAILS >>>
The writer reads the claims of the ruling (suva.knowledge) in reading order, with the consideration, the status of
each rule and the principal rules of the contribution, plus the facts section. The examples are Suva summaries of
2025; the ten Suva summaries of 2026 Q1 stay out and measure the writer. When a written ruling has a Suva summary,
a judge compares the two: which statements of Suva's summary the German text covers (statements from
suva.knowledge.judge, cached), and which sentences of the German text the ruling does not support.

Usage: python -m suva.summary data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/summaries/held-out.jsonl --held-out
       python -m suva.summary … data/summaries/2026-Q2.jsonl --shortlist data/shortlist/2026-Q2.jsonl --top 10
"""

import argparse
import asyncio
import json
import re
import statistics
from collections import Counter
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, Field

from suva.agent import Agent
from suva.knowledge.judge import SPLIT, SummaryInput
from suva.knowledge.models import ParagraphInput
from suva.knowledge.source import Section, split_ruling
from suva.terminology.acts import normalize
from suva.terminology.base import TermBase, TermSheet
from suva.terminology.mine import HouseTerm

HELD_OUT: Final = (
    "8C_223/2025",
    "8C_314/2025",
    "8C_348/2025",
    "8C_351/2025",
    "8C_368/2025",
    "8C_450/2025",
    "8C_508/2025",
    "8C_525/2025",
    "8C_613/2025",
    "9C_65/2025",
)
LANGUAGES: Final = ("de", "fr")
EXAMPLES: Final = ("8C_154/2025", "8C_177/2025", "9C_382/2025")
WRITER_NAME: Final = "summary-v6"
MAX_FACTS: Final = 4000

WRITER_INSTRUCTIONS: Final = """\
You write the summary of a Swiss Federal Supreme Court ruling for Suva, the largest Swiss accident insurer. Suva's
lawyers keep the rulings that matter for accident insurance claims and write one summary in German and one in
French for each. Claims handlers and lawyers read these summaries in Suva's knowledge base to learn what the court
held and to cite it in their own cases. Your summary replaces the lawyer's draft, so it must be legally exact and
read like the examples.

The input holds the Knowledge objects of the ruling: the facts section, the contribution (what the ruling adds to
case law) and the claims in reading order. Each claim has its consideration (E. 4.1), its kind and, for a rule of
law, its status (restated, specified, new, changed). Principal claims carry the contribution.

What Suva's summaries keep:
- Every holding of this ruling (specified, new, changed), in general terms. It is the core of the summary.
- The rules of law that frame the holdings: the legal basis and the settled rule that the holding refines, for
  example the purpose of the integrity compensation or the time limit of Art. 56 Abs. 2 ATSG. Suva's lawyers cite
  these too.
- Rules of procedure that the court decides or makes precise, because Suva conducts its own proceedings: an
  irreparable disadvantage under Art. 93 BGG, the review of facts under Art. 105 Abs. 3 BGG, delay of justice, the
  question whether a point is a question of law.
- As many facts as the holdings need: who the insured person is, the accident or the health damage, what the
  insurer decided. Short summaries open with the holding; longer ones tell the case and end with the holding.
- The court's reasoning on the decisive question and the outcome: who must do what after a remand (take the
  addressee from the outcome claim; the court remands to the insurer, the IV office or the cantonal court).
- A short remark ("Anmerkung" / "Remarque") only when the ruling leaves a question open for accident insurance.
What they leave out: boilerplate on admissibility and the standard of review, costs, BGE citations, the procedural
history, and the weighing of evidence that only concerns this case. Completeness of the legal statements matters
more than brevity, but each rule appears once.

Shape: one paragraph in this order. (1) The case in one or two sentences: the insured person, the accident or the
health damage, what the insurer decided and what is in dispute. (2) The rules: "Das Bundesgericht erinnert daran,
dass …" for settled rules, "Das Bundesgericht hält fest / präzisiert, dass …" for holdings ("Le Tribunal fédéral
rappelle / précise que …"), each followed by its consideration: "(E. 4.1.2)" in German (never "Erw."), "(consid. 4.1.2)" in French.
(3) How the court applies them to the case, in one or two sentences. (4) The outcome. Keep the summary as short as
its content allows: Suva's summaries have about 180 words (about 100 for one holding, at most 250). A ruling with one clear
holding may open with the holding instead of the case.

Style: plain and precise, past tense for the facts and present tense for the rules. Name the parties by role ("der
Versicherte", "die Versicherte", "l'assuré", "l'assurée", "die Suva", "l'office AI"), never by the anonymised
placeholder (A.________). Leave out dates, amounts and side issues that the rules do not need. Write the French
text as a French lawyer writes it for French readers, not as a translation of the German text. Use only what the
input states; do not add facts, figures or rules. State each rule as its claim states it: keep its conditions,
alternatives and figures exactly, and do not merge two rules into one sentence that changes them. Name things with
the ruling's own words (the object of an accident, the decision of the insurer).

Terminology: the input holds the ruling's terminology. `articles` gives each cited provision with its citation and
official wording in German and French; cite it in the form of each language and take the French or German wording
of a provision from there. `terms` gives the German and French term for the ruling's concepts, courts and roles;
source "suva" marks Suva's own terms, which come first. Use these terms in each language; do not invent another
term for a concept that the list names.
"""

JUDGE_INSTRUCTIONS: Final = """\
You check a generated summary (German or French) of a Swiss Federal Supreme Court ruling. The ruling's paragraphs
are at hand; the ruling may be in another language than the summary. When a Suva lawyer summarised the same ruling,
the reference holds the statements of law of that summary, in the language of the generated summary.
- coverage: for each reference statement, covered (the generated summary expresses the same legal content),
  partial (it expresses part of it, or less precisely) or missing. No reference statements: no coverage.
- unsupported: each sentence of the generated summary that states a fact, a figure or a rule that the ruling does
  not support, with the reason. A sentence that is supported but phrased differently is not unsupported; a term
  that names a different thing (a fracture for an injury, a stepladder for a running board) is unsupported.
"""


class SummaryClaim(BaseModel):
    reference: str
    kind: str
    status: str | None
    principal: bool
    text: str


class WriterInput(BaseModel):
    case: str
    decided: str
    language: str
    area: str
    subject: str
    lower_court: str
    suva_party: bool
    facts: str
    contribution: str
    claims: list[SummaryClaim]
    terminology: TermSheet


class WriterOutput(BaseModel):
    reason: str = Field(description="Scratchpad: the holdings to keep, the facts they need, the shape of the summary.")
    text_de: str
    text_fr: str


class StatementCoverage(BaseModel):
    statement: str
    coverage: Literal["covered", "partial", "missing"]


class UnsupportedSentence(BaseModel):
    sentence: str
    reason: str


class SummaryJudgeInput(BaseModel):
    case: str
    language: Literal["de", "fr"]
    reference_statements: list[str]
    generated: str
    paragraphs: list[ParagraphInput]


class SummaryJudgement(BaseModel):
    reason: str
    coverage: list[StatementCoverage]
    unsupported: list[UnsupportedSentence]


FRENCH_LEFTOVER_RE: Final = re.compile(r"\b(Abs\.|UVG|UVV|ATSG|IVG|IVV|BGG|E\. \d|Erw\.)")
GERMAN_LEFTOVER_RE: Final = re.compile(r"\b(al\.|LAA|OLAA|LPGA|LAI|RAI|LTF|consid\.)")
CHECKED_KINDS: Final = frozenset({"concept", "court", "institution"})


def leftovers(output: "WriterOutput") -> list[str]:
    """Citation forms of the other language: German forms in the French text and French forms in the German text."""
    return FRENCH_LEFTOVER_RE.findall(output.text_fr) + GERMAN_LEFTOVER_RE.findall(output.text_de)


def house_term_use(output: "WriterOutput", reference_fr: str, house: list[HouseTerm]) -> tuple[int, int]:
    """Of Suva's recurring French terms that the reference uses, how many our French text uses too."""

    def uses(text: str, term: str) -> bool:  # whole words: "loi" is not in "emploi"
        return re.search(rf"\b{re.escape(normalize(term))}\b", normalize(text)) is not None

    used = [t for t in house if t.kind in CHECKED_KINDS and t.count >= 2 and uses(reference_fr, t.fr)]
    return sum(uses(output.text_fr, t.fr) for t in used), len(used)


JUDGE: Final = Agent("judge-summary", JUDGE_INSTRUCTIONS, SummaryJudgement, judge=True)


def writer_input(ruling: dict, extraction: dict, terms: TermBase) -> WriterInput:
    paragraphs = split_ruling(ruling["text"])
    references = {p.id: p.reference for p in paragraphs}
    principal = set(extraction["contribution"]["principal"])
    claims = [
        SummaryClaim(
            reference=next((references[q["paragraph"]] for q in c["quotes"] if q["paragraph"] in references), ""),
            kind=c["kind"],
            status=c["rule"]["status"] if c["rule"] else None,
            principal=c["id"] in principal,
            text=c["text"],
        )
        for c in extraction["claims"]
        if c["kind"] != "procedural"
    ]
    return WriterInput(
        case=ruling["case"],
        decided=ruling["decided"],
        language=ruling["language"],
        area=ruling["area"],
        subject=ruling["subject"],
        lower_court=ruling["lower_court"],
        suva_party=ruling["suva_party"],
        facts="\n".join(p.text for p in paragraphs if p.section is Section.FACTS)[:MAX_FACTS],
        contribution=extraction["contribution"]["summary"],
        claims=claims,
        terminology=terms.sheet_for(extraction),
    )


async def write_summaries(
    cases: list[str], rulings: dict[str, dict], extractions: dict[str, dict], terms: TermBase, concurrency: int = 16
) -> list[WriterOutput]:
    """The German and French summaries of the rulings; `rulings` and `extractions` also hold the EXAMPLES."""
    summaries = {s["case"]: s for s in json.loads(Path("docs/data-map.json").read_text(encoding="utf-8"))["summaries"]}
    examples = [
        (
            writer_input(rulings[case], extractions[case], terms),
            WriterOutput(
                reason="", text_de=summaries[case]["text_de"].strip(), text_fr=summaries[case]["text_fr"].strip()
            ),
        )
        for case in EXAMPLES
    ]
    writer = Agent(WRITER_NAME, WRITER_INSTRUCTIONS, WriterOutput, examples=examples)
    return await writer.run_many(
        [writer_input(rulings[case], extractions[case], terms) for case in cases],
        labels=cases,
        session=f"{writer.name} {len(cases)} rulings",
        concurrency=concurrency,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("rulings", type=Path)
    parser.add_argument("extractions", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cases", nargs="*", default=[])
    parser.add_argument("--held-out", action="store_true", help="The ten Suva summaries of 2026 Q1.")
    parser.add_argument("--shortlist", type=Path, help="Write the top rulings of a shortlist (suva.relevance).")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--concurrency", type=int, default=16)
    args = parser.parse_args()

    rulings = {r["case"]: r for r in map(json.loads, args.rulings.open(encoding="utf-8"))}
    extractions = {e["case"]: e for e in map(json.loads, args.extractions.open(encoding="utf-8"))}
    summaries = {s["case"]: s for s in json.loads(Path("docs/data-map.json").read_text(encoding="utf-8"))["summaries"]}
    cases = list(args.cases) + (list(HELD_OUT) if args.held_out else [])
    if args.shortlist:
        cases += args.shortlist.read_text(encoding="utf-8").strip().split(", ")[: args.top]

    terms = TermBase.from_env()
    outputs = asyncio.run(write_summaries(cases, rulings, extractions, terms, args.concurrency))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as out:
        for case, output in zip(cases, outputs, strict=True):
            out.write(json.dumps({"case": case} | output.model_dump(), ensure_ascii=False) + "\n")
    print(f"{len(outputs)} summaries in {args.out}")

    totals = judge(cases, outputs, rulings, summaries, terms.house, WRITER_NAME)
    for language in LANGUAGES:
        statements = sum(totals[f"{language} {c}"] for c in ("covered", "partial", "missing"))
        coverage = (
            f"coverage {totals[f'{language} covered'] / statements:.0%} covered, "
            f"{(totals[f'{language} covered'] + totals[f'{language} partial']) / statements:.0%} with partial; "
            if statements
            else ""
        )
        print(f"{language}: {coverage}{totals[f'{language} unsupported']} unsupported sentences")
    house = f"Suva terms {totals['house_used']}/{totals['house_total']}; " if totals["house_total"] else ""
    print(f"{house}leftovers {totals['leftovers']}; median words {totals['median_words']}")


def judge(
    cases: list[str],
    outputs: list[WriterOutput],
    rulings: dict[str, dict],
    summaries: dict[str, dict],
    house: list[HouseTerm],
    writer: str,
) -> Counter[str]:
    """Judge both languages of every summary: coverage of Suva's statements when Suva summarised the ruling,
    unsupported sentences always. Print the findings per ruling and return the totals."""
    paragraphs = {
        case: [
            ParagraphInput(id=p.id, section=p.section, reference=p.reference, text=p.text)
            for p in split_ruling(rulings[case]["text"])
            if p.section is not Section.HEADER
        ]
        for case in cases
    }
    totals: Counter[str] = Counter()
    for language in LANGUAGES:
        referenced = [case for case in cases if case in summaries]
        splits = asyncio.run(
            SPLIT.run_many(
                [SummaryInput(case=case, summary=summaries[case][f"text_{language}"]) for case in referenced],
                labels=referenced,
                session="judge summary statements",
            )
        )
        statements = {case: split.statements for case, split in zip(referenced, splits, strict=True)}
        judgements = asyncio.run(
            JUDGE.run_many(
                [
                    SummaryJudgeInput(
                        case=case,
                        language=language,
                        reference_statements=statements.get(case, []),
                        generated=getattr(output, f"text_{language}"),
                        paragraphs=paragraphs[case],
                    )
                    for case, output in zip(cases, outputs, strict=True)
                ],
                labels=cases,
                session=f"judge summary {writer} {language}",
            )
        )
        for case, judgement in zip(cases, judgements, strict=True):
            counts = Counter(c.coverage for c in judgement.coverage)
            totals.update({f"{language} {kind}": n for kind, n in counts.items()})
            totals[f"{language} unsupported"] += len(judgement.unsupported)
            print(f"{case} {language}: {dict(counts)}, unsupported {len(judgement.unsupported)}")
            for sentence in judgement.unsupported:
                print(f"  unsupported: {sentence.sentence[:120]} — {sentence.reason[:160]}")
    for case, output in zip(cases, outputs, strict=True):
        totals["leftovers"] += len(leftovers(output))
        if case in summaries:
            found, used = house_term_use(output, summaries[case]["text_fr"], house)
            totals["house_used"] += found
            totals["house_total"] += used
    totals["median_words"] = int(statistics.median(len(o.text_de.split()) for o in outputs))
    return totals


if __name__ == "__main__":
    main()

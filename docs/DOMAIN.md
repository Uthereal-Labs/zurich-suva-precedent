# Knowledge model of a court ruling

The shortlist and the summaries work on Knowledge objects, not on raw text. This document defines what each
object means for a Federal Supreme Court ruling, and which objects carry Suva's relevance signal. The model
comes from the data: 59 relevance labels (2025 Q4, 2026 Q1) and 55 Suva summaries (see [DATA.md](DATA.md)).

## Anatomy of a ruling

| Part | Content | Example (8C_313/2024) |
| --- | --- | --- |
| Header | Court, chamber, date, bench (judges), parties, subject, lower court | Bench of 3; IV office against the insured person |
| Facts (Sachverhalt / Faits / Fatti) | History of the case, numbered A., B., C. | Rent reduced from a full pension to 27.5 % |
| Considerations (Erwägungen / Considérants / Considerandi) | Numbered E. 1, E. 1.1, … | E. 1 admissibility, E. 2 standard of review, E. 3 legal question, E. 4 statements of law, E. 5–6 application, E. 7 costs |
| Operative part (Dispositiv) | Numbered orders | 1. The appeal is dismissed. |

Suva's summaries keep the **statements of law** and drop the admissibility and review boilerplate, the
appraisal of evidence, the application to the facts of the case and the costs. The summary of 8C_313/2024
keeps E. 4.1 (comparison base for a revision), E. 5.2–5.3 (an earlier revision ground can still be used) and
E. 6.1 (the doctor assesses health, not the labour market). It cites considerations as "E. 4.3.2" (DE) and
"consid. 4.3.2" (FR).

## Objects

The stages follow the Knowledge object pipeline: source, evidence, statements, claims, relationships,
contributions, then one ontology object for each ruling. Each object keeps its provenance (consideration
number and exact quote). Content that no object represents is recorded as a gap.

### Evidence: one consideration paragraph

Source preparation splits the ruling deterministically into paragraphs with their consideration number
(`E. 4.1`). Each paragraph gets one disposition:

| Disposition | Meaning | Example |
| --- | --- | --- |
| `law` | States, interprets or restates the law | "Gemäss Art. 17 Abs. 1 ATSG wird die Invalidenrente … revidiert, wenn …" |
| `question` | States what is in dispute | "Streitig und zu prüfen ist, ob …" |
| `application` | Applies the law to the facts of this case | "Die Beschwerdeführerin vermag keine Indizien aufzuzeigen …" |
| `evidence_appraisal` | Weighs reports, expert opinions, testimony | "Das kantonale Gericht mass dem Gutachten Beweiskraft bei …" |
| `procedure` | Admissibility, standard of review, costs | "Die Gerichtskosten werden … auferlegt (Art. 66 Abs. 1 BGG)." |
| `facts` | Facts of the case | Paragraphs of the Sachverhalt |

### Statement: one exact quote

A contiguous quote from one evidence paragraph that carries one meaning. Statements are verified as exact
substrings of the source.

### Claim: one typed assertion of the court

| Claim kind | Meaning |
| --- | --- |
| `legal_question` | The question that the court answers, or a question that it expressly leaves open |
| `rule_of_law` | An abstract statement of law (Rechtssatz) that holds beyond this case, or a holding: the court's general answer to a legal question, also when stated while applying the law. One claim for each criterion. |
| `application` | The rule applied to this case (subsumption) |
| `finding` | A finding of fact or an appraisal of evidence |
| `procedural` | Admissibility, cognition, costs, simplified procedure |
| `outcome` | The decision on the appeal |

A `rule_of_law` carries its meaning:

| Field | Values |
| --- | --- |
| `force` | `requirement`, `permission`, `prohibition`, `definition`, `test` (a criterion or method), `burden` (allocation of proof) |
| `status` | `restated` (settled case law, cited), `specified` (settled law made more precise, or a holding of this ruling), `new` (no earlier rule), `changed` (departs from earlier case law) |
| `norms` | Provisions it interprets, German abbreviations (`Art. 17 Abs. 1 ATSG`) |
| `concepts` | Legal concepts (`Rentenrevision`, `Verwertbarkeit der Restarbeitsfähigkeit`, `versicherter Verdienst`, `natürlicher Kausalzusammenhang`) |
| `scope` | `accident` (UVG/UVV), `general_part` (ATSG: applies to all branches, also accident insurance), `branch_specific` (IV, AHV, …), `procedure` (BGG) |
| `precedents` | Cited BGE and rulings, with `cites`, `confirms`, `specifies` or `departs` |

### Relationships

| Predicate | From → to |
| --- | --- |
| `answers` | rule_of_law → legal_question |
| `applies` | application → rule_of_law |
| `supports` | finding → application |
| `refines` | rule_of_law → rule_of_law (a more precise statement) |
| `departs_from` | rule_of_law → precedent |

### Contribution: what the ruling adds to case law

One contribution per ruling groups its principal rules of law with their conditions, exceptions and
rationale, and states:

- `novelty`: the highest `status` of its principal rules (`restated` < `specified` < `new` < `changed`).
- `transferability`: whether the rule binds accident insurance: `direct` (UVG/UVV), `general_part`
  (ATSG concept shared with accident insurance), `indirect` (IV or other branch, relevant only through
  coordination, for example the invalidity assessment), `none`.
- `summary`: one sentence in the language of the ruling.

### Ontology object: `Ruling`

| Field | Source |
| --- | --- |
| `case`, `decided`, `published`, `chamber`, `language` | Crawl metadata |
| `bench` | `single`, `three`, `five` (header) |
| `procedure` | `ordinary`, `simplified` (Art. 109 BGG), `single_judge` (Art. 108 BGG) |
| `branch` | `accident`, `invalidity`, `other` (legal area and norms) |
| `bge_planned` | Star in the bger.ch daily list |
| `parties` | Appellant, respondent, `suva_party`, other accident insurer |
| `lower_court` | Court and date |
| `legal_questions`, `outcome` | Claims |
| `contribution` | Contribution |

## Relevance for Suva

Measured on 2025 Q4 + 2026 Q1 (59 relevant of 3,934 rulings):

| Signal | Relevant / all |
| --- | --- |
| Not accident or invalidity insurance | 0 / 3,639 |
| No decision on the merits (single judge, not entered, struck off) | 0 / 75 |
| Accident insurance, on the merits, bench of 5 | 6 / 6 |
| Accident insurance, on the merits, bench of 3 | 36 / 62 |
| Invalidity insurance, on the merits | 16 / 151 |
| Star "planned for BGE" | 5 / 6 |

Working hypothesis for the shortlist: a ruling is relevant when it decides an accident insurance case on the
merits, or when its holdings or rules reach accident insurance (`general_part`, or invalidity rules used in the
accident invalidity assessment). Novelty alone does not decide: Suva also summarises rulings that restate settled
law (8C_313/2024: all rules restated), because a clear holding on a recurring question is useful in practice.
Routine application to facts and evidence appraisal without a general holding are not relevant.

## Extraction quality

The shortlist is only as good as the objects. Each extraction version is measured before use:

| Check | Method |
| --- | --- |
| Exact statements | Every statement is a substring of its evidence paragraph |
| Valid provenance | Every consideration number exists in the ruling |
| Coverage | Every consideration paragraph has a disposition |
| Rule recall | The statements of law in Suva's summaries (55) are found among the extracted `rule_of_law` claims |
| Hand annotation | 10 rulings (5 relevant, 5 not) annotated by hand: dispositions, principal rules, novelty, scope |

Rule recall is measured on the 55 rulings with a Suva summary (`make knowledge-eval`). Each summary is split once into
its statements of law (209), so every version is scored against the same reference; statements that the ruling does
not contain are Suva's own commentary (3) and do not count.

| Version | Pipeline | Found as `rule_of_law` | Captured (rule or application) | Missing |
| --- | --- | --- | --- | --- |
| v1 | One call per ruling | 67 % | 82 % | 37 |
| v1.1 | Same, prompt for holdings, criteria, open points | 69 % | 83 % | 36 |
| v2 | One call per consideration, then one synthesis call | 84 % | 97 % | 6 |

v1 skipped statements in long rulings and kept holdings inside application paragraphs. v2 reads each consideration
on its own and keeps every statement that holds beyond the case. All 65 eval rulings pass the checks in every
version (v2: 4,048 quotes, 63 snapped to the exact span, 8 claims without a grounded quote recorded as gaps).
v2 costs about 0.012 USD per ruling with the development model.

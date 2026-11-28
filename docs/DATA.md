# Challenge data

`make data-map` parses the files in `judgements/` and writes `docs/data-map.json`.

## `judgements/Export_*.html`: human summaries (55)

These files are **not** court rulings. Each file is one Suva summary of a Federal Supreme Court ruling:

- Title in the language of the ruling ("BGer-Urteil", "Arrêt du TF", "Sentenza del TF").
- `Text DE` and `Text FR`: two separately written summaries. The French text is usually 15–25% longer and has the same number of paragraphs.
- `Link zum Urteil`: a bger.ch link. The `aza://DD-MM-YYYY-<case>` part holds the decision date and the case number.
- `Autor`: Frei Thomas (37), Lüthi Christophe (14), Villa Rebeca (3).

Chambers: 8C (50), 9C (3), 4A (1). Decisions from July 2025 to March 2026. German length: 8 to 673 words, median 179.
Usual structure: facts, legal question with the article ("Art. 22 Abs. 2 lit. c UVV" / "art. 22 al. 2 let. c OLAA"), reasoning, outcome. The court considerations are cited as "(E. 4.3.2)" / "(consid. 4.3.2)".

## `judgements/BG_Urteile_2025_Q4_2026_Q1.xlsx`: relevance labels (60)

The rulings that Suva's lawyers found relevant: 28 in 2025 Q4, 32 in 2026 Q1.
Columns: quarter, case number, date when the summary was written, internal SharePoint link (not usable).

- The quarter is the quarter of the **decision date**. The summary follows 17 to 76 days later (median 37).
- 59 federal rulings (8C: 53, 9C: 6) and 1 cantonal ruling (Basel-Landschaft, 5 February 2026).

## Overlap

| Group | Count | Use |
|---|---|---|
| Labelled and summarised | 32 | Relevance label and reference summary |
| Labelled only | 28 | Relevance label (crawl the ruling) |
| Summarised only (July–September 2025) | 23 | Style examples; relevant to Suva |

## Rulings (`data/rulings/`, not in git)

Suva's list is complete for 2025 Q4 and 2026 Q1. Every other ruling decided in these quarters is not relevant.

| Command | Result |
| --- | --- |
| `make data-fetch` | Download the shared crawl (GitHub release `data-v1`) and parse it. Use this. |
| `make crawl` | Crawl again: list the rulings and download the missing HTML files (about 2 minutes, 8 workers). |
| `make rulings` | Parse `html/` into `rulings.jsonl` and add the labels (about 5 seconds). |
| `make data-pack` | Upload a new crawl as the release asset. |
| `make bger-lists` | Save the bger.ch daily lists of new rulings with the local Chrome (about 6 minutes, 1 page per second). |
| `make bger-check` | Compare the lists with the crawl. Write `data/bger/missing.json`. |
| `make bger-rulings` | Download the missing rulings from bger.ch. |

Source: [entscheidsuche.ch](https://entscheidsuche.ch), the open mirror of Swiss court decisions, plus bger.ch for the rulings that the mirror does not have. `bger_url` links each ruling to bger.ch.

Completeness: the bger.ch daily lists of new rulings (every weekday from 1 July 2025 to 27 November 2026) are the official index. They list 7,773 rulings decided from July 2025 to June 2026. All of them are in the crawl: 7,772 from the mirror and 1 (2E_5/2024) from bger.ch. 6 more rulings are in the mirror but in no daily list; the crawl keeps them.
bger.ch blocks fast clients (Imperva "Error 15" at 3 tabs without pauses). `make bger-lists` uses 1 tab, about 1 page per second, and stops at once on a block.

| Quarter (decision date) | Rulings | Label |
| --- | --- | --- |
| 2025 Q3 | 1,749 | `relevant` (23 with a Suva summary), else `unknown` |
| 2025 Q4 | 1,931 | 28 `relevant`, 1,903 `not_relevant` |
| 2026 Q1 | 2,004 | 31 `relevant`, 1,973 `not_relevant` |
| 2026 Q2 | 2,096 | `target` |

Fields of `rulings.jsonl`: `case`, `cases`, `decided`, `quarter`, `chamber` (`008` = 8C), `chamber_name`, `language`, `label`, `bger_url`, `source_url`, `subject`, `lower_court`, `parties`, `suva_party`, `judges`, `outcome`, `operative_part`, `laws_cited` (German abbreviations), `precedents_cited`, `published` and `area` (from the bger.ch lists), `text`.
The parser finds the subject, parties and operative part in more than 99 % of the rulings, and the lower court in more than 96 %.

First signals (Q4 + Q1):

| | Relevant (59) | Not relevant (3,875) |
| --- | --- | --- |
| Chamber 8C | 90 % | 9 % |
| Suva is a party | 47 % | 1 % |
| Cites UVG or UVV | 56 % | 1 % |

## Terminology (`data/terminology/`, not in git)

The summaries use the term base for the German and French wording (`suva.terminology`). `make terms` builds it; `make data-pack` shares it.

| File | Source | Content |
| --- | --- | --- |
| `laws.jsonl` | Fedlex consolidated XML (UVG, UVV, ATSG, ATSV, IVG, IVV, BGG, BV) | 1,198 articles, DE and FR aligned by paragraph, with the version date |
| `suva-terms.jsonl` | Suva's 55 summaries, pairs mined by an agent | Suva's house terms; each pair occurs verbatim in both texts |
| `aligned-terms.jsonl` | FX harness with the term-base tools | DE and FR term of each concept of the summarised rulings; each term is in the law text or in at least 3 rulings |

Measured on the 10 held-out and the 10 top Q2 rulings: 100 % of the cited provisions of the 8 acts resolve in both languages; 52–63 % of the concepts have a DE and FR term (house terms alone: 17–20 %). A hand check of 30 aligned terms found 2 wrong.

`make terms-server` serves the term base over MCP for the app (`search_house_terms`, `search_law`, `search_rulings`, `term_sheet`).

## Case-law graph (`data/graph/`, not in git)

The history of social insurance case law, for the movement check of the shortlist (`suva.graph`). `make history` downloads it, `make graph` builds it, `make data-pack` shares it.

| File | Source | Content |
| --- | --- | --- |
| `data/history/` | entscheidsuche.ch, chambers 8 and 9, 2020 to 2025-06-30 | 8,397 rulings in the shape of `data/rulings/`, labels unknown |
| `data/leading/`, `leading.jsonl` | entscheidsuche.ch, BGE part V (CH_BGE_007) | 3,306 leading cases: headnote DE/FR/IT, docket of the original ruling (1,344), norms (1,006), change of case law (122), refinement (130) |
| `relations.jsonl` | Agent `relations-v2` on the 5,176 history rulings decided on the merits by a bench | Principal holdings with status, norms, concepts and each cited precedent with its relation and the citing words |
| `rulings.jsonl`, `holdings.jsonl` | `suva.graph.build`: history and corpus (principal Knowledge objects) | 9,789 rulings, 17,901 holdings, 32,587 links; a link only to a precedent that the ruling text cites, target "BGE 141 V 9" or the docket |

Measured: 99.4 % of the part-V citations in the candidates resolve to a leading case. Relations: the agent labels about 99 % of the links "confirms"; "specifies" and "departs" only where the court says so. On 6 history rulings that a headnote marks as a change, 3 come out with a changed holding. 14 % of the agent's links name a precedent that the text does not cite; the build drops them.

`python -m suva.graph.server` serves the graph over MCP (`line`, `cited_by`, `precedent`, `search_holdings`). Every tool takes `before`: a check sees only the case law before the ruling, and Suva's labels only of earlier quarters.

## Gists (`data/gists/`, not in git)

`make gists QUARTER="2026 Q2"` writes `data/gists/2026-Q2.jsonl`: a gist for each excluded ruling near Suva's areas
that has no Knowledge objects (`suva.gist`): DE and FR gist, the legal question, the holding with an exact quote and
its consideration (`verified`: the quote is in the text), and the angle for Suva. A row with `blocked` is a call that
the endpoint refused.

## Whys (`data/whys/`, not in git)

`make whys QUARTER="2026 Q2"` writes `data/whys/2026-Q2.jsonl`: the legal reason for the grade of each ruling of grade
2 to 4, in DE and FR (`suva.why`), from its Knowledge objects and assessment or from its gist. The run reads the grades
from the database, so `make db-load` comes first and a second `make db-load` loads the Whys. Grade 1 has a fixed
sentence for its court division in the app.

## App database (Postgres, `suva.db`)

`make db-load` (or `make stack-load` in Docker) reads the pipeline files into Postgres: rulings with Suva's label, Knowledge objects, assessments, triage and movement checks, summaries, gists, Whys, the submitted order and the first bger.ch daily list of each ruling (`data/bger/lists`). With each ruling it stores what the app needs from its text: the topic and the weighed medical evidence (`suva.trends`) and the case-law signals of its wording (`suva.caselaw`). A second load updates in place and keeps the results of jobs. The relevance rules page measures the accepted rulings (grade 3 or 4) on the labelled quarters from these tables (recall, precision, F2, the rulings that a rule excludes). The API (`suva.api`) computes the grade (1 to 4) and the reason of each ruling from these tables and the rules of the grade that the experts save on the relevance rules page, with the near signal (`suva.gist.near`, stored at load) and the angle of the gist; the decisions of the experts (grades, edits, approvals) are an event log in the same database. The schema is in `src/suva/db/schema.py`; the API contract is `src/web/openapi.json`.

## Law watch (Postgres, `suva.lawwatch`)

`make law-watch` refreshes the law watch in the database. The API of the stack does the same at start and every 24 hours (`SUVA_LAW_WATCH=on`).

| Table | Source | Content |
| --- | --- | --- |
| `law_versions` | Fedlex SPARQL (`fedlex.data.admin.ch/sparqlendpoint`) and the consolidated XML | The versions of UVG, UVV, ATSG, ATSV, IVG and IVV from the newest version before two years ago; the articles DE and FR. A future date: adopted, not in force yet. |
| `law_changes` | Two neighbouring versions | Each paragraph that a version adds, changes or removes, with the DE and FR text before and after |
| `parliament_items` | Federal Assembly OData (`ws.parlament.ch/odata.svc/Business`) | Open bills, initiatives, motions, postulates and interpellations of the last two years that name a watched act (abbreviation or title in the German text) |
| `law_checks` | The refresh | Time, queries and downloads of each refresh |

Diff mode: one SPARQL query lists the versions. A refresh downloads only a version that is not in the database, so a refresh without a new version downloads no law text. A refresh needs 1 SPARQL query and 1 or 2 OData queries.

## Development split

- Triage: learn from 2025 Q3–Q4, predict 2026 Q1 over all crawled rulings, and measure recall and F2 against the 32 Q1 labels.
- Summaries: use the 2025 summaries as examples. Hold out the 10 Q1 2026 summaries (8C_223, 8C_314, 8C_348, 8C_351, 8C_368, 8C_450, 8C_508, 8C_525, 8C_613/2025 and 9C_65/2025) for comparison.

## Decision date, not publication date

The labels follow the decision quarter. 20 of the 59 labelled rulings were published in the next quarter (for example 8C_613/2025: decided 27 March 2026, published 16 April 2026, labelled Q1). So the Q2 2026 target is the rulings decided from April to June 2026. Publication follows the decision after 22 days (median) and up to about 11 months.

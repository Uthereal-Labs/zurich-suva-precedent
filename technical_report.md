# Technical report — Suva case-law radar, KnowledgeObjects

- **Challenge partner:** Suva
- **Challenge:** Identification of relevant Federal Court judgements and preparation of a legal summary
- **Event:** On-site Zurich
- **Team:** KnowledgeObjects — Wael, João, Julien, Victor, Riccardo
- **Demo:** no video yet (the UI is in progress; it reads the app data described in section 2)

## 1. Summary

Each quarter, Suva's lawyers read about 2,000 rulings of the Federal Supreme Court, keep about 30 and write a German
and a French summary of each. We turn each candidate ruling into **Knowledge objects**: the claims of the court,
each with an exact quote and its consideration (E. 4.2), the rules of law with their status (restated, specified,
new, changed), and what the ruling adds to case law. On these objects, explicit rules and a relevance agent build
the shortlist. A **triage harness** then checks each ruling against the case law since 2020 and against Suva's own
earlier decisions, and puts the rulings it would keep first. A writer produces the German and French summaries in
Suva's style, with the official law text and Suva's own terms. On the labelled quarters, the shortlist finds 94 %
(2026 Q1) and 96 % (2025 Q4) of the rulings that Suva kept. 19 and 21 of the top 30 are relevant. Our summaries
cover 93–97 % of the statements of Suva's held-out summaries, fully or in part.

## 2. Architecture

```
entscheidsuche.ch, bger.ch ─► crawl ─► rulings ─► rules (exclude / include) ─► candidates (~130–190 per quarter)
                                                                                     │
                     Knowledge objects (claims, quotes, rules, contribution) ◄───────┘
                                       │
        relevance agent ─► score ─► shortlist (cut-off 0.45) ─► triage harness ─► submission order, core / review tier
                                                                  │  tools (MCP): Suva's earlier decisions,
                                                                  │  case-law graph, ruling text
        summary writer (DE + FR) ◄── term base (Fedlex law text, Suva terms, aligned terms) ◄── top 10
                                       │
                         app data (JSON, with JSON Schema contract) ─► UI
```

| Component | Code | What it does |
| --- | --- | --- |
| Crawl | `suva.crawl`, `suva.bger` | All rulings from July 2025 to June 2026 (7,780), checked against the bger.ch daily lists; history 2020–2025 for the graph |
| Rules | `suva.shortlist` | Ordered policies, each with its measured precision: not a candidate, no decision on the merits, single judge (exclude); BGE planned + accident insurance (include) |
| Knowledge objects | `suva.knowledge` | One model call per consideration, then one synthesis call. Every quote is grounded in its paragraph, or the claim is removed |
| Relevance agent | `suva.relevance` | Typed agent on the ruling dossier: relevance, topics, German explanation. Score = branch baseline + 0.5 × relevance |
| Triage harness | `suva.triage` | FX agent with MCP tools: decides keep / leave out / unsure with a criterion of Suva's practice, the earlier decisions it compared and the reasons |
| Case-law graph | `suva.graph` | 9,789 rulings, 3,306 leading cases (BGE part V), 17,901 holdings, 32,587 typed links (confirms, specifies, departs). Every read takes a `before` date |
| Term base | `suva.terminology` | Fedlex law text DE/FR aligned by provision; 950 Suva term pairs mined from its summaries; terms aligned by an FX harness |
| Summary writer | `suva.summary` | German and French summary from the Knowledge objects, the facts and the term sheet; a judge compares it with Suva's summary |
| App | `suva.db`, `suva.api`, `src/web` | Postgres holds the pipeline outputs and the experts' decisions (an event log). A typed API (OpenAPI, generated TypeScript types) serves the web app. Docker Compose runs all of it on one host |
| Assistant | `suva.assistant` | Ask Precedent: a harness with read-only tools over the app data, the user guide and the case-law graph; every statement cites its ruling and consideration, and the app shows each step live. All 10 typical questions answered correctly, median 7 s (`make assistant-eval`) |

Every model call is a typed agent (Pydantic input and output, goal-oriented instructions, curated examples from
Suva's summaries) or a **harness**: the same typed contract, run in FX, an open-source agent runner, with read-only
MCP tools. Answers are cached, and a ledger records the cost of each call.

### Target architecture (mandatory)

The solution is deployable in all three settings: **a) on-premise**, **b) air-gapped** and **c) sovereign Swiss
cloud**. At runtime it needs only an OpenAI-compatible model endpoint (`LLM_BASE_URL`). Apertus v1.5 runs on the
organisation's own GPUs (for example with vLLM) or at CSCS. Everything else runs locally:

| Part | Build time (network) | Runtime |
| --- | --- | --- |
| Rulings, history, leading cases | entscheidsuche.ch, bger.ch | Local files |
| Law text | Fedlex SPARQL and XML | Local files |
| FX harness runner | GitHub (source), Zig compiler | Local binary |
| MCP servers (graph, decisions, terms) | — | Local Python processes (stdio) |
| Model | — | Apertus endpoint (`LLM_*` variables) |
| Traces (optional) | Docker image | Local Langfuse |

In an air-gapped setting, the new rulings of a quarter come in as a file transfer of the crawl; no other part needs
a network connection.

## 3. Use of Apertus

- **Model:** Apertus v1.5 (8B or 70B) through the Keera gateway, set by `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY`.
- **How it is used:** agents (extraction, relevance, writer, judges) and tool use (FX harnesses with MCP tools).
- **Status:** we did not receive a gateway key during the hackathon. All results in this report come from a hosted
  OpenAI-compatible development model. Moving to Apertus is a change of configuration: the agents use plain JSON
  schemas (`LLM_OUTPUT_MODE` selects native, tool or prompted output for models without native structured output),
  and the harness runner takes any OpenAI-compatible connection. The numbers must be measured again on Apertus;
  every evaluation is one `make` command (section 6).

## 4. Data

| Data | Source | Licence | Use |
| --- | --- | --- | --- |
| Federal Supreme Court rulings 2020–2026 | entscheidsuche.ch, bger.ch | Official decisions, not protected by copyright (Art. 5 URG) | Input, history |
| Leading cases (BGE part V), headnotes | entscheidsuche.ch | As above | Case-law graph |
| Consolidated law text (UVG, UVV, ATSG, ATSV, IVG, IVV, BGG, BV) | Fedlex | Official texts (Art. 5 URG) | Term base, writer |
| 55 Suva summaries, 60 relevance labels | Challenge material (`judgements/`) | Provided by Suva for the challenge | Examples, evaluation, Suva terms |

The rulings are published anonymised by the court. The data is not in git: `make data-fetch` downloads the crawl and
the derived files from the repository release. The labels are complete for 2025 Q4 and 2026 Q1: a ruling not on
Suva's list is not relevant. 2026 Q1 is the development quarter, and its ten Suva summaries are held out from every
prompt and from the term base used to evaluate the writer.

## 5. Evaluation

**Shortlist** (all rulings of the quarter; examples of the relevance agent excluded):

| Quarter | Shortlisted | Recall | Precision | F2 | Relevant in top 10 / top 30 |
| --- | --- | --- | --- | --- | --- |
| 2025 Q4 | 52 | 96 % | 46 % | 0.79 | 8 / 21 |
| 2026 Q1 | 82 | 94 % | 35 % | 0.70 | 7 / 19 |
| 2026 Q2 (submission) | 86 | — | — | — | — |

The cut-off and the relevance prompt were set on these two quarters, so they are not held-out estimates. The cut-off
(0.45) is below the one with the best F2 (0.50), because Suva weighs recall first.

**What we tried for precision.** An error analysis found a hard limit in the labels: about 10 of the 21 accident
false positives of 2026 Q1 have a near-identical ruling that Suva kept. We compared the approaches on both quarters:

| Approach | 2026 Q1 R / P / F2 | 2025 Q4 R / P / F2 |
| --- | --- | --- |
| Score with cut-off 0.45 (submission set) | 94 % / 35 % / 0.70 | 96 % / 46 % / 0.79 |
| Score with cut-off 0.50 (best F2) | 90 % / 41 % / 0.73 | 88 % / 63 % / 0.81 |
| Triage harness without Suva's earlier decisions | 35 % / 52 % / 0.38 | 24 % / 75 % / 0.28 |
| Triage harness with Suva's earlier decisions | 55 % / 61 % / 0.56 | 48 % / 75 % / 0.52 |
| Same, with a default per branch (accident keep, invalidity leave out) | 81 % / 56 % / 0.74 | 80 % / 71 % / 0.78 |
| Core tier: shortlisted and kept by the harness | 81 % / 58 % / 0.75 | 80 % / 74 % / 0.79 |
| Movement check against case law, added to the score | AUC 0.61, F2 lower | AUC 0.53, F2 lower |

No approach raises F2 on both quarters above the score with a cut-off of 0.50. Suva weighs recall first, so the
submission uses the lower cut-off of 0.45, keeps the full shortlist and uses the harness for the order: its kept
rulings come first, which raises the relevant rulings in the top 30 from 17 to 19 (Q1) and from 20 to 21 (Q4). The
lower cut-off finds 3 more relevant rulings and adds 14 to 20 rulings to each list; the relevant rulings in the top 10
and the top 30 stay the same. The app shows the harness reason and the earlier Suva decisions for each ruling.

**Summaries** (the ten held-out Suva summaries of 2026 Q1; a judge agent splits Suva's summary into statements and
checks each one against our text, and checks each sentence of our text against the ruling):

| Language | Statements covered | Covered or partly covered | Sentences not supported by the ruling |
| --- | --- | --- | --- |
| German | 72 % | 97 % | 1 |
| French | 81 % | 93 % | 0 |

The French text is written separately from the German one, with the official French law text and Suva's French
terms. No German citation forms remain in the French texts ("Abs.", "E."). Median length 233 words (Suva: 179).

**Knowledge objects** (55 rulings with a Suva summary): 84 % of the statements of law in Suva's summaries are found
as rules, and 97 % as rules or applications. All quotes are exact substrings of their paragraph.

## 6. Limitations

- **Model:** all numbers come from the development model, not from Apertus (section 3). A smaller model can need
  more examples or simpler outputs; the harnesses need tool use.
- **Labels:** two labelled quarters with 59 relevant rulings. Suva's decisions are not always consistent, which caps
  precision. The 2026 Q2 list cannot be measured before Suva's own list exists.
- **Precision:** about 1 in 3 shortlisted rulings in Q1 is relevant. The review tier makes the other rulings fast
  to check, but it does not remove them.
- **Case-law relations:** the relation agent finds 3 of 6 known changes of case law (the BGE headnote flags all 6),
  and 14 % of its links name a precedent that the ruling does not cite (the graph build drops them).
- **Summaries:** the judge is a model too. The held-out set has 10 rulings. Our texts are longer than Suva's.
- **Not tested:** rulings in Italian (few in social insurance), rulings outside chambers 8C and 9C that Suva keeps.

## 7. Reproducibility

- **Hardware:** a laptop. No GPU is needed except for the model endpoint.
- **Commit:** the head of `main` at submission. Python 3.12 with `uv`; the FX runner at the revision in the
  `Makefile` (`FX_REVISION`), built with Zig 0.17.
- **Steps:** see the README, "Run the pipeline": `make data-fetch`, `knowledge`, `shortlist`, `fx`, `triage`,
  `terms`, `summaries`, `db-load`. The evaluations: `make shortlist QUARTER="2026 Q1"`,
  `make triage QUARTER="2026 Q1"`, `make summaries-eval`, `make knowledge-eval`.
- **Determinism:** every answer is cached by model, instructions, examples and input. The data release holds our
  cache, so a re-run with the same model name gives the same numbers without model calls. A fresh run (another
  model, for example Apertus) gives new answers and the usual variation of model output.
- **Cost:** all development runs together cost about 23 USD with the development model. A quarter costs about
  3 USD: Knowledge objects about 2 USD, relevance and triage about 1 USD, summaries a few cents.

## License

Creative Commons Attribution 4.0 (CC-BY-4.0). All HackApertus projects are open-sourced.

## References

- entscheidsuche.ch, open mirror of Swiss court decisions. https://entscheidsuche.ch
- Federal Supreme Court of Switzerland, rulings and daily lists. https://www.bger.ch
- Fedlex, the publication platform for federal law. https://www.fedlex.admin.ch
- FX, open-source agent runner (fork used here). https://github.com/Uthereal-Labs/fx
- Model Context Protocol. https://modelcontextprotocol.io

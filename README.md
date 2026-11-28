# Hack Apertus Zurich — Challenge Partner: Suva

## 🎯 The Challenge

### Identification of relevant Federal Court judgements and preparation of a legal summary

Team **KnowledgeObjects**: a shortlist of the Federal Supreme Court rulings relevant for Suva, with reasons, and German and French summaries in Suva's style. See [technical_report.md](technical_report.md).
<br>
<br>

Template repository for [Hack Apertus](https://hackapertus.ch/) submissions.
Every project keeps the same layout, so organizers and judges find the same
things in the same place.

Submissions must use the v1.5 Apertus model family.
The submission must comply with the [HackApertus T&C](https://hackapertus.ch/terms-and-conditions) and the [model and challenge requirements](https://hackapertus.notion.site/zurich-challenges-model-requirements)


## 🔧 Resources & Tools

Check our resources & tools page for more information:
[Resources & Tools](https://hackapertus.notion.site/zurich-resources-tools)

| Models           | URL                                      |
|------------------|------------------------------------------|
| Apertus v1.5 8B  | [huggingface.co/swiss-ai/Apertus-v1.5-8B](https://huggingface.co/swiss-ai/Apertus-v1.5-8B)  |
| Apertus v1.5 70B | [huggingface.co/swiss-ai/Apertus-v1.5-70B](https://huggingface.co/swiss-ai/Apertus-v1.5-70B) |

## The structure

Keep the files and directories as shown below — don't rename or move them.

| Path | What it is |
| --- | --- |
| `README.md` | The challenge description and submission requirements |
| `technical_report.md` | The deeper write-up: architecture, evaluation, limitations |
| `pitch/`, `KnowledgeObjects_Pitch.pdf` | The pitch deck: its source, the rules to change it ([pitch/README.md](pitch/README.md)) and the built PDF |
| `challenge_description.md` | Complete Challenge description incl. deliverables
| `LICENSE` | Apache-2.0 |
| `src/` | Your code |

## Environment

- Include instructions for running the project in your technical report.
- Use the following environment variables:
```
LLM_NAME — name and version of the model
LLM_BASE_URL — endpoint base URL
LLM_API_KEY — your API key
```

## 📦 Submission Requirements & Deliverables

The submission must:
1. follow the template repo and include all prerequisite files and definitions
2. run end-to-end when judges try to run it

### Git repo (URL)
- Create your repo from this template (**Use this template**).
- Keep the layout as it is: don't rename or move its files.
- Set the repo to PUBLIC (Settings --> Collaborators --> Manage Visibility)
- Submit the URL of YOUR Git repo (keep it to 'public').

### Technical Report (pdf)
- Update [technical_report.md](technical_report.md) in this repository with all the details for your submission.
- Upload a pdf of your technical report to the root of the repo, named as `TeamName_Report.pdf`.
- Format: pdf, max. 6 pages w/o references
- Submit the pdf of the technical report.

### Demo video (URL)
- Max. 2 min demo video of your prototype
- Add the link to the **Demo** field at the top of [technical_report.md](technical_report.md)
- Submit the URL of the video.

### Pitch deck (pdf)
- Max. 10 slides

## Getting started

1. Click **Use this template** to create your own repository.

## License

All Hack Apertus projects are open-sourced. Please check our Terms & Conditions for specific licensing details (6. What you build is open source): https://hackapertus.ch/terms-and-conditions

## Support

### FAQ
💡 https://hackapertus.ch/faq

### Contact

💬 In case you have questions, join the conversation on Discord. Alternatively, send an email to “hello@hackapertus.ch”.

## Development

Requires [uv](https://docs.astral.sh/uv/) and Docker. Run `make install` once: it installs the dependencies and the git hooks. Copy `.env.example` to `.env` and set the model endpoint.

| Command | What it does |
| --- | --- |
| `make up` / `make down` | Start or stop the local Langfuse for model traces: http://localhost:33100 (`dev@suva.local` / `suva-local-dev`) |
| `make fix` | Fix lint findings and format the code (Ruff) |
| `make check` | Run every hook on every file: whitespace, Ruff, ty, pytest (same as CI) |
| `make data-map` | Map the challenge data to `docs/data-map.json` (see [docs/DATA.md](docs/DATA.md)) |

### Run the pipeline

The model is any OpenAI-compatible endpoint (`LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` in `.env`). For Apertus on the Keera gateway, also set `FX_PROTOCOL=openai-chat-completions` and `FX_SYSTEM_MESSAGES=merged` for the FX harnesses. `JUDGE_LLM_*` keeps one fixed judge for the evaluations. Every model call is cached, so a second run costs nothing. `QUARTER` selects the quarter (default `"2026 Q2"`). Run the steps in this order:

| Step | Command | Result |
| --- | --- | --- |
| 1. Data | `make data-fetch` | Rulings July 2025 – June 2026, term base, and case-law graph from the release `data-v1` |
| 2. Knowledge objects | `make knowledge` | Claims, rules and contribution of each candidate ruling (`data/knowledge/`) |
| 3. Shortlist | `make shortlist QUARTER="2026 Q2"` | Rules, then the relevance score; `data/shortlist/2026-Q2.txt` in the submission format |
| 4. FX harness | `make fx` | Builds the harness runner (needs Zig 0.17) |
| 5. Triage | `make triage QUARTER="2026 Q2"` | The triage harness decides each candidate; the submission lists its kept rulings first |
| 6. Term base | `make terms QUARTER="2026 Q2"` | Law text DE/FR, Suva's terms, aligned terms of the top rulings |
| 7. Summaries | `make summaries QUARTER="2026 Q2"` | German and French summaries of the top 10 (`data/summaries/`) |
| 8. Database | `make db-load` | Local Postgres (Docker) with the rulings and every pipeline output |
| 9. App | `make app` | API and web app on http://localhost:5183 (development) |

To run the whole app in Docker (database, API, web), locally or on a server: `make stack` and `make stack-load`. See [infra/app/README.md](infra/app/README.md).

Optional: `make movement` (case-law check of each holding, shown in the app), `make history` and `make graph` (build the case-law graph again), `make summaries-eval` and `make knowledge-eval` (measure against Suva's summaries). `make help` lists every target.

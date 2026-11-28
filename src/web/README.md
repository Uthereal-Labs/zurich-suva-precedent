# Web app: Regeste

The web app shows one quarter of Federal Supreme Court rulings to Suva's legal experts.

| Screen | Content |
| --- | --- |
| Briefing | The rulings sorted by grade (1 to 4; 3 and 4 are accepted), with the reasons, the German and French summary, the original text and the history. A consideration link opens the cited text with the matching passage marked. The expert can change the grade, edit a summary and approve it. After the approval come the next steps: inform a team (an e-mail in the expert's mail program) and export. Each step goes into the history. |
| Relevance rules | The features and their weights. The page shows which rulings change grade when a weight changes; "Save" applies the weights to the grades of all rulings, for all experts. It lists the corrections of the expert and the measures of grades 3 and 4 on Suva's lists (from the API). |
| Changes in case law | The rulings that change, specify or confirm case law or set a new leading case (`suva.caselaw`). A ruling that moves case law raises an alert with the words of the court. |
| Trends | Over every quarter of the corpus (`suva.trends`): the expert hours saved per month, Suva's results by topic and by lower court, growing topics, rejected medical reports and the reversal rate of each lower court. |

## Run

| Command | Result |
| --- | --- |
| `make db-load` | Starts the local Postgres (Docker), applies the migrations and loads the pipeline data. Run it once, and again after a pipeline run. |
| `make app` | Starts the database, the API (port 8800) and the app (http://localhost:5183). Vite sends `/api` to the API. |
| `make api` / `make web` | Start one of the two. |
| `make openapi` | Writes `openapi.json` from the API and generates `src/api/schema.ts`. Run it after a change of an API model; commit both. The generator lives in `tools/openapi` (it needs TypeScript 5; the app uses TypeScript 7). |
| `npm run check` (in `src/web`) | Type check, lint (oxlint), tests (Vitest) and build. `make check` runs it too. |

The app uses Vite, React, TypeScript, Tailwind CSS, Base UI and TanStack Query. It reads all data from the API (`src/suva/api`) through the hooks in `src/api`; the contract is `openapi.json`. The API stores the decisions of the experts (status, edits, approval, requests), so all browsers see them. "Summarise" and "Add a ruling" start a job of the API (`summarise`, `assess`); the pane shows its state and reads the ruling again when the job ends. "Add a ruling" works for the rulings of the quarter in the database.

## Deploy

`infra/app/web.Dockerfile` builds the app and serves it with Caddy, which sends `/api` to the API. See [`infra/app/README.md`](../../infra/app/README.md). The file `public/_headers` asks search engines not to index the site.

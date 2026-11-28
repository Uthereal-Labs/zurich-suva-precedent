# API: build rules

The API serves the pipeline data and stores the decisions of Suva's legal experts. The web app (`src/web`) is its
only client. The rules of the root [`AGENTS.md`](../../../AGENTS.md) apply; these rules add what is special to the API.

## One source of truth

Pydantic models → OpenAPI spec (`src/web/openapi.json`) → TypeScript types (`src/web/src/api/schema.ts`). After you
change a model or a route, run `make openapi` and commit both files. CI regenerates them and fails on a difference.

## Layout

| File | Content |
| --- | --- |
| `app.py` | `create_app()`: routers, error handlers, OpenAPI settings. No routes here. |
| `models.py` | The API models: `<Name>Output` for responses, `<Name>Input` for request bodies. |
| `errors.py` | `APIError` and the error codes. |
| `routers/<resource>.py` | One router for each resource (quarters, rulings, decisions, jobs, trends). |
| `repository.py` | Read access to the database: the rulings of a quarter with their grade, one ruling in full. |
| `store.py` | Write access: the decisions of the experts as an event log, and the rules of the grade that they save. |
| `assistant.py` | Turns of the app assistant (suva.assistant): run in background threads, steps streamed from the trace file, transcript stored. |
| `jobs.py` | Work of the pipeline on one ruling (summarise), queued in the database and run in one background thread. |

## Database

Postgres (`src/suva/db`): `schema.py` holds the tables, Alembic migrations change them (`make db-revision`), and `make db-load` loads the pipeline files with upserts. A test fails when the schema and the migrations differ. The tests run against a Postgres container (testcontainers; `SUVA_TEST_DATABASE_URL` reuses a running database).

## Rules

| Rule | Check |
| --- | --- |
| A route is thin: it reads its input, calls the repository, the store or a job, and returns a model. Logic that is not about HTTP lives in those modules or in the pipeline. | review |
| Every response is a model that inherits `APIOutput`; every body is a model that inherits `APIInput` (unknown fields are an error). No `Any` and no untyped `dict` in a response. | ✓ test |
| A field has a type that says what it holds: `Literal` or `StrEnum` for closed sets, `date` for dates. Describe a field when its name does not say everything. | review |
| A field with a default is required in the spec (the server always sends it), so the client does not check for a missing value. | ✓ `APIOutput` |
| An error is `APIError(status, code, message)`. The code is a `Literal` of `errors.py`, and the route lists its error responses, so the codes are in the spec. Do not raise `HTTPException`. | ✓ test |
| A route never invents data. The app shows no content without a source: no samples, no simulated results. | review |
| Use `def` routes: the work is file and SQLite input and output; FastAPI runs them in a thread pool. | review |
| Log with `logging`; do not print. | ✓ ruff (`T20`) |
| Test each route with the test client and small fixtures in `tests/fixtures/api/`. | review |

LANGFUSE := docker compose -f infra/langfuse/compose.yaml

.PHONY: help report up down logs install fix lint typecheck test check data-map crawl rulings data-pack data-fetch bger-lists bger-check bger-rulings knowledge knowledge-eval shortlist summaries summaries-eval fx fx-revision assistant-eval gists whys terms law-watch terms-server history graph movement triage web api app openapi db db-load db-revision stack stack-load stack-down deploy deploy-data pitch

help: ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'

up: ## Start the local Langfuse for model traces (http://localhost:33100, dev@suva.local / suva-local-dev)
	$(LANGFUSE) up -d --wait

down: ## Stop the local Langfuse (keeps its data)
	$(LANGFUSE) down

logs: ## Follow the local Langfuse logs
	$(LANGFUSE) logs -f --tail 50

install: ## Install dependencies and the git hooks
	uv sync
	npm ci --ignore-scripts --prefix src/web
	npm ci --ignore-scripts --prefix src/web/tools/openapi
	uv run pre-commit install

fix: ## Fix lint findings and format the code
	uv run ruff check --fix .
	uv run ruff format .

lint: ## Lint and check formatting without changes
	uv run ruff check .
	uv run ruff format --check .

typecheck:
	uv run ty check

test:
	uv run pytest -q

check: ## Run every hook on every file, as CI does
	uv run pre-commit run --all-files

pitch: ## Render the pitch deck (pitch/deck.html) to KnowledgeObjects_Pitch.pdf and to pictures in pitch/out; needs Chrome
	./pitch/render.sh

data-map: ## Map the template data (summaries and relevance labels) to docs/data-map.json
	uv run python -m suva.data_map judgements docs/data-map.json

DATA_RELEASE := data-v1
DATA_ARCHIVE := data/rulings.tar.gz

crawl: ## Download the Federal Supreme Court rulings (July 2025 to June 2026) to data/rulings. Run again to resume.
	uv run python -m suva.crawl data/rulings

rulings: ## Parse the crawled rulings, add the labels and write data/rulings/rulings.jsonl
	uv run python -m suva.rulings data/rulings judgements data/bger

data-pack: ## Pack data/rulings and upload it as a GitHub release asset
	tar -czf $(DATA_ARCHIVE) -C data rulings/index.jsonl rulings/bger-index.jsonl rulings/html bger/lists \
		terminology/laws.jsonl terminology/suva-terms.jsonl terminology/aligned-terms.jsonl \
		history/rulings.jsonl graph/leading.jsonl graph/relations.jsonl graph/rulings.jsonl graph/holdings.jsonl \
		triage app llm/cache
	gh release view $(DATA_RELEASE) >/dev/null 2>&1 || gh release create $(DATA_RELEASE) --title "Crawled rulings" --notes "Federal Supreme Court rulings from entscheidsuche.ch. Unpack with make data-fetch."
	gh release upload $(DATA_RELEASE) $(DATA_ARCHIVE) --clobber

data-fetch: ## Download and unpack the shared rulings to data/rulings, then parse them
	mkdir -p data
	gh release download $(DATA_RELEASE) --pattern rulings.tar.gz --dir data --clobber
	tar -xzf $(DATA_ARCHIVE) -C data
	$(MAKE) rulings

bger-lists: ## Save the bger.ch daily lists of new rulings (opens Chrome: solve the bot wall once)
	uv run python -m suva.bger lists data/bger

bger-check: ## Compare the bger.ch lists with the crawl; write data/bger/missing.json
	uv run python -m suva.publications data/bger data/rulings

bger-rulings: ## Download the rulings in data/bger/missing.json from bger.ch (opens Chrome)
	uv run python -m suva.bger rulings data/bger --crawl data/rulings

knowledge: ## Extract the Knowledge objects of all candidate rulings (model calls; cached)
	uv run python -m suva.knowledge.extract data/rulings/rulings.jsonl data/knowledge/extractions.jsonl --set candidates --concurrency 32
	uv run python -m suva.knowledge.quality data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/knowledge/review

knowledge-eval: ## Measure extraction quality on the rulings with a Suva summary (checks and rule recall)
	uv run python -m suva.knowledge.extract data/rulings/rulings.jsonl data/knowledge/eval.jsonl --set eval --concurrency 32
	uv run python -m suva.knowledge.quality data/rulings/rulings.jsonl data/knowledge/eval.jsonl data/knowledge/review-eval
	uv run python -m suva.knowledge.judge data/rulings/rulings.jsonl data/knowledge/eval.jsonl data/knowledge/recall-eval.jsonl

QUARTER ?= 2026 Q2
CHROME ?= /Applications/Google Chrome.app/Contents/MacOS/Google Chrome
empty :=
space := $(empty) $(empty)

shortlist: ## Score the candidate rulings of QUARTER for Suva (model calls; cached); prints F2 on labelled quarters
	uv run python -m suva.relevance data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/shortlist --quarter "$(QUARTER)" --concurrency 64

summaries: ## Write DE/FR summaries of the top 10 shortlisted rulings of QUARTER (model calls; cached)
	uv run python -m suva.summary data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/summaries/$(subst $(space),-,$(QUARTER)).jsonl --shortlist data/shortlist/$(subst $(space),-,$(QUARTER)).txt --top 10

summaries-eval: ## Write the ten held-out 2026 Q1 summaries and compare them with Suva's (term base from 2025 Q3+Q4 only)
	cp data/terminology/laws.jsonl data/terminology/suva-terms-q3q4.jsonl data/terminology-exp/
	SUVA_TERMS_DIR=data/terminology-exp SUVA_TERMS_HOUSE=suva-terms-q3q4.jsonl FX_BIN=$(FX_BIN) uv run python -m suva.terminology.align \
		data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/terminology-exp --cases $(TERM_CASES)
	SUVA_TERMS_DIR=data/terminology-exp SUVA_TERMS_HOUSE=suva-terms-q3q4.jsonl uv run python -m suva.summary data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/summaries/held-out.jsonl --held-out

FX_REVISION := 946770223ab0ee6150cfa9c7f788f2f4a7a20531
FX_BIN ?= $(CURDIR)/.tools/fx/zig-out/bin/fx
# The writer examples and the held-out rulings need their terms too (suva.summary EXAMPLES and HELD_OUT).
TERM_CASES := 8C_154/2025 8C_177/2025 9C_382/2025 8C_223/2025 8C_314/2025 8C_348/2025 8C_351/2025 8C_368/2025 \
	8C_450/2025 8C_508/2025 8C_525/2025 8C_613/2025 9C_65/2025

gists: ## Write the gists of the excluded rulings near Suva's areas in QUARTER (data/gists; model calls; cached)
	uv run python -m suva.gist data/rulings/rulings.jsonl data/knowledge/extractions.jsonl data/gists --quarter "$(QUARTER)"

whys: db ## Write the legal reason for the grade of each ruling of grade 2 to 4 in QUARTER (data/whys; reads the database; model calls; cached)
	uv run python -m suva.why data/whys --quarter "$(QUARTER)"

assistant-eval: ## Measure the app assistant on ten typical questions: correctness, time, cost (needs make fx and the database)
	FX_BIN=$(FX_BIN) uv run python -m suva.assistant.evaluate

fx-revision: ## Print the pinned FX revision (for the Docker build)
	@echo $(FX_REVISION)

fx: ## Build the FX harness (github.com/Uthereal-Labs/fx at FX_REVISION) into .tools/fx; needs Zig 0.17
	test -d .tools/fx || git clone https://github.com/Uthereal-Labs/fx.git .tools/fx
	git -C .tools/fx fetch -q origin && git -C .tools/fx checkout -q $(FX_REVISION)
	cd .tools/fx && zig build -Doptimize=ReleaseSafe

terms: ## Build the term base: Fedlex law text, Suva house terms, terms of the rulings to summarise (model calls; cached)
	uv run python -m suva.terminology.laws data/terminology
	uv run python -m suva.terminology.mine data/terminology/suva-terms.jsonl
	FX_BIN=$(FX_BIN) uv run python -m suva.terminology.align data/rulings/rulings.jsonl data/knowledge/extractions.jsonl \
		data/terminology --cases $(TERM_CASES) --shortlist data/shortlist/$(subst $(space),-,$(QUARTER)).txt

law-watch: db ## Refresh the law watch: new Fedlex versions of the watched acts (diff mode) and the business of the Federal Assembly
	uv run python -m suva.lawwatch

terms-server: ## Serve the term base over MCP (streamable HTTP) for the app
	uv run python -m suva.terminology.server --http

history: ## Download the history for the case-law graph: chambers 8 and 9 since 2020, all leading cases of part V
	uv run python -m suva.crawl data/history --start 2020-01-01 --end 2025-06-30 --hierarchy CH_BGer_008 CH_BGer_009
	uv run python -m suva.crawl data/leading --start 1900-01-01 --end 2026-12-31 --hierarchy CH_BGE_007

graph: ## Build the case-law graph from the history: leading cases, relations (model calls; cached), holdings
	uv run python -m suva.graph.leading data/leading data/graph/leading.jsonl
	uv run python -m suva.graph.relations data/history/rulings.jsonl data/graph/relations.jsonl
	uv run python -m suva.graph.build data/graph

movement: ## Check the scored candidates of QUARTER against the case-law graph (FX harness; cached)
	FX_BIN=$(FX_BIN) uv run python -m suva.graph.movement --quarter "$(QUARTER)"

triage: ## Decide each scored candidate of QUARTER with the triage harness (FX; cached); app data shows it as tiers
	FX_BIN=$(FX_BIN) uv run python -m suva.triage.harness --quarter "$(QUARTER)"

report: ## Render technical_report.md to KnowledgeObjects_Report.pdf (pandoc and Google Chrome)
	pandoc technical_report.md -s --metadata pagetitle="KnowledgeObjects report" -c docs/report.css --embed-resources -o /tmp/report.html
	"$(CHROME)" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf=KnowledgeObjects_Report.pdf /tmp/report.html

web: ## Start the web app on http://localhost:5183 (Vite; it proxies /api to make api)
	cd src/web && npm run dev

app: db ## Start the database, the API and the web app (http://localhost:5183)
	$(MAKE) -j2 api web

api: ## Start the API on http://localhost:8800 (reads data/; docs at /docs)
	uv run uvicorn suva.api.app:app --reload --port 8800

openapi: ## Write the API spec (src/web/openapi.json) and its TypeScript types (src/web/src/api/schema.ts); commit both
	uv run python -m suva.api.openapi src/web/openapi.json
	cd src/web/tools/openapi && npx --no-install openapi-typescript ../../openapi.json -o ../../src/api/schema.ts --alphabetize

db: ## Start the local Postgres (compose.yaml) and apply the migrations
	docker compose up -d --wait db
	uv run python -m suva.db upgrade

db-load: db ## Load the pipeline files of data/ into the database (upserts; keeps the results of jobs)
	uv run python -m suva.db.load data

db-revision: ## Write a migration from the changes of suva.db.schema: make db-revision MESSAGE="add column x"
	uv run python -m suva.db revision "$(MESSAGE)"

stack: export FX_REVISION := $(FX_REVISION)
stack: ## Build and start the whole app in Docker (database, API, web) on http://localhost:8080 (SUVA_PORT)
	docker compose up -d --build --wait

stack-load: ## Load the pipeline files of data/ into the database of the stack
	docker compose exec api python -m suva.db.load data

stack-down: ## Stop the stack (the database volume stays)
	docker compose down

deploy: ## Build the checked-out commit and start it on the app host (AWS_PROFILE; see infra/app/README.md)
	infra/app/deploy.sh app

deploy-data: ## Copy the pipeline files of data/ to the app host and load them into its database
	infra/app/deploy.sh data

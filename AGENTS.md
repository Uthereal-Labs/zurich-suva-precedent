# Agent Context

This repository is the KnowledgeObjects submission for the Suva challenge at Hack Apertus Zurich. The rules below apply to people and to coding agents.

## First Steps

- Before you edit code, write a brief plan.
- Run `make install` once. It installs the dependencies and the git hooks.
- Use `uv` for Python tooling. Search with `rg`.
- Read [`challenge_description.md`](challenge_description.md) and [`docs/DATA.md`](docs/DATA.md) before you change the pipeline.
- Read [`src/web/AGENTS.md`](src/web/AGENTS.md) before you change the web app: design, theme, components and code rules.
- Read [`src/suva/api/AGENTS.md`](src/suva/api/AGENTS.md) before you change the API.
- Read [`pitch/README.md`](pitch/README.md) before you change the pitch deck.

## Validation

| Command | Use |
| --- | --- |
| `make fix` | Fix lint findings and format the code. |
| `make check` | Run all hooks on all files: whitespace, Ruff, ty, pytest, and for the web app tsc, oxlint, Vitest and the build. CI runs the same command. |

- For a narrow edit, run `uv run ruff check path/to/file.py` first.
- Do not merge when CI is red.

## Git

- Make one branch for each Linear ticket (project "Hack Apertus"). Do not use underscores in branch names.
- Merge to `main` only through a pull request, with a squash merge. Do not push to `main`.
- Write commit messages and PR descriptions in STE. Put the ticket ID in the PR title or body.

## Writing

- Write in ASD-STE100 Simplified Technical English: short sentences, active voice, one instruction in each sentence. Use the same term for the same concept.
- Keep explanations concise. This applies to code comments, docs, PRs, tickets and chat replies.
- Use tables for lists of facts.
- Keep documentation next to the code that owns it: a `README.md` or the module docstring. Use `docs/` only for the template items (diagrams for `technical_report.md`) and for data notes.
- Do not keep plans, diaries or dated measurements as documentation. Keep only the durable conclusion. Git history is the archive.
- Update a document in the same change as the code that it explains.

## Public Repository

This repository becomes public at submission. Everything in it is open source.

- Do not commit secrets, API keys, internal hostnames, internal paths, internal product names or customer data.
- Read model access from the environment: `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY`. Keep a `.env.example`, never a `.env`.
- Use Apertus v1.5 models only for the solution.
- Keep the template layout. Do not rename or move `README.md`, `technical_report.md`, `challenge_description.md`, `LICENSE`, `judgements/` or `src/`.

## Implementation Ladder

Use this order before you add code:

0. **YAGNI:** ask whether the code is necessary. Aim for simplicity and first-principle thinking.
1. **Standard library first:** use or adapt the Python standard library (parsing, paths, dataclasses, enums, datetime, collections, URLs).
2. **Installed dependency next:** use the dependencies that are already installed. Do not reinvent the wheel.
3. **New dependency last:** add a dependency only when it removes meaningful code or risk. Report it.
4. **DRY:** search for existing code that partially matches the need. Reuse it when it genuinely matches.
5. **Minimum code:** write the shortest maintainable diff that satisfies the requirement. Prefer deletion over addition. Prefer the fewest clear lines over clever density.

Rules:

- Adapt the existing shape. Do not invent a parallel shape.
- Do not add boilerplate or unrequested scaffolding.
- If a requirement is ambiguous, choose the smallest reversible implementation.

## Functions and Helpers

- Define a function only when it holds logic that is used in more than one place, or when it names a non-obvious domain step, isolates an external effect, or makes a long algorithm auditable.
- Do not extract a helper whose name only restates its code.
- A function that needs the state of a class is a method of that class.
- A function that does not need the state, but belongs to what one class does, is a `@staticmethod` of that class.
- A function that several modules share goes in a domain-named module (`crawl.py`, `scoring.py`). Use a package-local `utils.py` only when no better name exists.
- Import a `utils` module as a module: `from suva import utils`, then `utils.normalize_case(...)`.
- Order the methods of a class so that the class reads from top to bottom.

## Python Style

Module shape:

```python
"""Short concept summary.

DETAILS >>>
Use this block only for invariants that future maintainers must preserve.
"""

from typing import Final

from pydantic import BaseModel, Field

MAX_RULINGS: Final = 500


class RulingScore(BaseModel):
    """Relevance score of one ruling for Suva."""

    case: str = Field(..., description="Case number, for example 8C_178/2025.")
    score: float = Field(..., ge=0, le=1, description="Relevance for Suva.")
```

- Use module docstrings for real concepts. Do not write decorative paragraphs.
- Use `DETAILS >>>` only for non-obvious invariants.
- Import order: standard library, third party, local. Do not use wildcard imports.
- Put stable constants at the top. Use `Final` when a reassignment would be wrong.
- Use modern typing: `str | None`, `list[T]`, `dict[K, V]`.
- Use Pydantic for data that crosses a boundary: files on disk, API payloads, model inputs and outputs.
- Use dataclasses for Python-only value groups and runtime contexts.
- Use `StrEnum` or `Literal` for closed sets of values.
- Do not pass `dict[str, Any]` after a boundary. Model the stable keys.
- Pure names stay pure: `parse_summary`, `build_map`, `format_case`.
- Effectful names show the effect: `fetch_ruling`, `write_summaries`, `call_apertus`.

## Model Calls and Prompts

Every Apertus call is an agent with a typed contract. A task that must search or check (for example the wording of a term) is a harness (`suva.harness`): the same typed contract, run in FX with the task's MCP tools.

1. **Prompts:** make prompts complete and goal-oriented. Explain the aim of the task, the role of the step in the pipeline, and how its output is used. Do not describe the output format in the prompt; the typed output defines it.
2. **Input and output:** define `<Name>Input` and `<Name>Output` models in the same file as the agent.
   - The input holds only the information that the model needs for the task.
   - The output holds only what the model generates.
   - When a reasoning field helps, add `reason` as the **first** field of the output.
3. **Examples:** curate examples carefully. They set the quality bar.
   - Each example shows a different aspect or situation of the task.
   - Each example is a typed pair of `<Name>Input` and `<Name>Output`.
   - Take examples from the Suva summaries in `judgements/`. Do not use a held-out evaluation case as an example.

## Tests and Evaluation

- Put tests in `tests/`. Write a few specific tests. Remove tests that no longer earn their place.
- Do not write a hard-coded test for output quality. Measure quality with an evaluation run (recall, F2, comparison with human summaries) or a reviewer agent report.

## Report to the Developer

- New dependencies.
- CI or repository setting changes.
- Calls to external services that cost money or that send data out of the machine.

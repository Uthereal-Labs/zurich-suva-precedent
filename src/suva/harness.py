"""Harness: a model task that runs in FX with tools, under the same typed contract as suva.agent.Agent.

DETAILS >>>
An agent answers in one call; a harness lets the model work in steps: it calls tools, reads their results and
checks its answer before it gives it. FX (github.com/Uthereal-Labs/fx) runs the loop. Each run gets a private home
folder (FX reads $HOME/.fx) with one connection to the model endpoint of the agents (LLM_NAME, LLM_BASE_URL,
LLM_API_KEY) and the harness's MCP servers, so runs share no state and the user's FX setup
stays untouched. FX_PROTOCOL selects the wire protocol; FX_SYSTEM_MESSAGES=merged sends one system message, for chat
templates (Apertus) that accept no other. FX has no typed output: the instructions end with the JSON schema of the output, the final answer
is validated against it, and one repair turn in the same session fixes an invalid answer. A run that hangs ends at
RUN_TIMEOUT_S and is retried; inside a run, FX retries a silent stream after STALL_MS.
Answers are cached, and tokens go to the ledger, as for agents. Each run keeps its FX session and trace log in
data/llm/harness/<name>/<key>/ for inspection.
"""

import asyncio
import hashlib
import json
import os
import re
import shutil
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from suva.agent import DATA, Ledger, load_env

PROVIDER: Final = "suva"
EFFORTS: Final = ["none", "low", "medium", "high"]
RUN_TIMEOUT_S: Final = 300
STALL_MS: Final = 60_000
ATTEMPTS: Final = 3
JSON_RE: Final = re.compile(r"\{.*\}", re.S)


def fx_binary() -> str:
    """FX_BIN, or the fx on PATH."""
    binary = os.environ.get("FX_BIN") or shutil.which("fx")
    if not binary:
        raise RuntimeError("fx not found: build github.com/Uthereal-Labs/fx and set FX_BIN")
    return binary


def tool_settings() -> dict[str, str]:
    """The variables that select the data of the MCP servers; they go to the FX environment."""
    return {name: value for name, value in sorted(os.environ.items()) if name.startswith("SUVA_")}


def tool_data(servers: Iterable[str]) -> str:
    """A hash of the source files that the harness's MCP servers read: part of the cache key, so new data runs again.
    The aligned terms are an output of a harness and stay out, so a second run uses the cache."""
    terms = Path(os.environ.get("SUVA_TERMS_DIR", "data/terminology"))
    graph = Path(os.environ.get("SUVA_GRAPH_DIR", "data/graph"))
    sources = {
        "terminology": [terms / "laws.jsonl", *terms.glob("suva-terms*.jsonl")],
        "graph": [graph / f"{name}.jsonl" for name in ("rulings", "leading", "holdings")],
    }
    digest = hashlib.sha256()
    for path in sorted(path for server in servers for path in sources.get(server, []) if path.exists()):
        digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


@dataclass(frozen=True)
class Harness[InputT: BaseModel, OutputT: BaseModel]:
    """One model task with tools. `servers` maps an MCP server name to the Python module that runs it."""

    name: str
    instructions: str
    output_type: type[OutputT]
    servers: dict[str, str] = field(default_factory=dict)
    examples: Sequence[tuple[InputT, OutputT]] = field(default_factory=tuple)

    def system(self) -> str:
        """Instructions, curated examples, then the output contract."""
        examples = "\n\n".join(
            f"<example>\n<input>\n{given.model_dump_json(indent=1)}\n</input>\n"
            f"<output>\n{ideal.model_dump_json(indent=1)}\n</output>\n</example>"
            for given, ideal in self.examples
        )
        schema = json.dumps(self.output_type.model_json_schema())
        contract = f"Your final answer is one JSON object, and nothing else, valid against this JSON schema:\n{schema}"
        parts = (self.instructions, examples and f"<examples>\n{examples}\n</examples>", contract)
        return "\n\n".join(part for part in parts if part)

    def parse(self, final_output: str) -> OutputT:
        """The output model from the final answer, which may wrap the JSON object in text or a code fence."""
        if (match := JSON_RE.search(final_output)) is None:
            raise ValueError("the final answer holds no JSON object")
        return self.output_type.model_validate_json(match[0])

    def prepare(self, run: Path) -> dict[str, str]:
        """A private FX home for one run: the model connection and the MCP servers. Returns the run's environment."""
        model = os.environ["LLM_NAME"]
        metadata = {"context_window": 400_000, "max_output_tokens": 32_000, "supports_tool_use": True}
        connection = {
            "protocol": os.environ.get("FX_PROTOCOL", "openai-responses"),
            "base_url": os.environ["LLM_BASE_URL"].rstrip("/"),
            "auth": {"type": "bearer", "env": "LLM_API_KEY"},
            # A stream that the endpoint drops without closing the connection retries after a minute, not ten.
            "timeouts": {"stall_ms": STALL_MS},
            "model_metadata": {model: metadata | {"reasoning_efforts": EFFORTS}},
        }
        if system_messages := os.environ.get("FX_SYSTEM_MESSAGES"):
            connection["system_messages"] = system_messages
        # Only the harness's own MCP tools, without FX's per-call model review: they are read-only lookups, and the
        # review doubled the run time. Shell, file and web tools stay closed. FX gives a result over 16 KB as a
        # preview with a handle; read_tool_result reads the rest of it from the session.
        permission = {
            "*": "deny",
            "capability_search": "allow",
            "mcp_select_tool": "allow",
            "read_tool_result": "allow",
        }
        permission |= {f"mcp_{name}_*": "allow" for name in self.servers}
        settings = {
            "provider": PROVIDER,
            "providers": {PROVIDER: connection},
            "models": {PROVIDER: model},
            "permission": permission,
        }
        servers = {
            name: {"command": sys.executable, "args": ["-m", module], "env": {"PYTHONPATH": str(Path.cwd() / "src")}}
            for name, module in self.servers.items()
        }
        (run / ".fx").mkdir(parents=True, exist_ok=True)
        (run / ".fx" / "settings.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")
        (run / ".fx" / "mcp.json").write_text(json.dumps({"mcpServers": servers}, indent=1), encoding="utf-8")
        return {
            "HOME": str(run),
            "PATH": "/usr/bin:/bin",
            "FX_PROVIDER": PROVIDER,
            "FX_AUTO_UPGRADE": "0",
            "FX_TRACE_LOG": str(run / "fx-trace.log"),
            "LLM_API_KEY": os.environ["LLM_API_KEY"],
        } | tool_settings()

    async def run_once(self, given: InputT, run: Path, settings: Mapping[str, str] | None = None) -> OutputT:
        """Answer one input in the run folder `run`, without the cache. `settings` go to the FX environment of this
        run only (for example the trace file of an assistant turn)."""
        load_env()
        binary, model, system = fx_binary(), os.environ["LLM_NAME"], self.system()
        effort = os.environ.get("FX_EFFORT", "low")
        ledger = Ledger.from_env()
        ledger.check()
        environment = self.prepare(run.resolve()) | dict(settings or {})

        async def ask(prompt: str, resume: bool = False) -> dict:
            command = [
                binary,
                "ask",
                "--json",
                "--effort",
                effort,
                "--system",
                system,
                *(["--resume", "last"] if resume else []),
                prompt,
            ]
            for attempt in range(ATTEMPTS):
                process = await asyncio.create_subprocess_exec(
                    *command,
                    cwd=run,
                    env=environment,
                    stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                try:
                    stdout, stderr = await asyncio.wait_for(process.communicate(), RUN_TIMEOUT_S)
                except TimeoutError:
                    process.kill()
                    await process.wait()
                    if attempt == ATTEMPTS - 1:
                        raise RuntimeError(f"{self.name}: fx did not finish within {RUN_TIMEOUT_S} s ({run})") from None
                    continue
                result = json.loads(stdout or b"{}")
                usage = result.get("usage") or {}
                ledger.record(self.name, model, usage.get("input_tokens") or 0, usage.get("output_tokens") or 0)
                if result.get("exit_code", process.returncode):
                    raise RuntimeError(
                        f"{self.name}: fx failed: {result.get('error')} {stderr.decode()[-500:]} ({run})"
                    )
                return result
            raise AssertionError("unreachable")

        result = await ask(f"<input>\n{given.model_dump_json(indent=1)}\n</input>")
        try:
            return self.parse(result["final_output"])
        except ValueError as error:  # also a ValidationError
            repair = f"Your final answer is not valid: {error}. Give the corrected JSON object only."
            return self.parse((await ask(repair, resume=True))["final_output"])

    async def run_many(
        self, inputs: Sequence[InputT], labels: Sequence[str] = (), concurrency: int = 8, skip_failures: bool = False
    ) -> list[OutputT | None]:
        """Answer each input, from the cache when possible, with at most `concurrency` FX runs at a time.

        With `skip_failures`, an input whose runs all fail gives None (and a printed note) instead of an error.
        """
        load_env()
        binary, model, system = fx_binary(), os.environ["LLM_NAME"], self.system()
        effort = os.environ.get("FX_EFFORT", "low")
        data = tool_data(self.servers)
        version = (
            await (
                await asyncio.create_subprocess_exec(binary, "--version", stdout=asyncio.subprocess.PIPE)
            ).communicate()
        )[0]
        cache = DATA / "cache" / self.name
        cache.mkdir(parents=True, exist_ok=True)
        gate = asyncio.Semaphore(concurrency)

        async def answer(given: InputT, label: str) -> OutputT:
            text = given.model_dump_json(indent=1)
            key = hashlib.sha256(
                f"{version}\n{model}\n{effort}\n{tool_settings()}\n{data}\n{system}\n{text}".encode()
            ).hexdigest()[:24]
            cached = cache / f"{key}.json"
            if cached.exists():
                return self.output_type.model_validate_json(cached.read_text(encoding="utf-8"))
            async with gate:
                run = DATA / "harness" / self.name / key
                output = await self.run_once(given, run)
            (run / "label.txt").write_text(label + "\n", encoding="utf-8")
            cached.write_text(output.model_dump_json(indent=1), encoding="utf-8")
            return output

        names = list(labels) or [""] * len(inputs)
        results = await asyncio.gather(
            *(answer(given, label) for given, label in zip(inputs, names, strict=True)), return_exceptions=skip_failures
        )
        for label, result in zip(names, results, strict=True):
            if isinstance(result, BaseException):
                print(f"{self.name}: skipped {label}: {result}")
        return [None if isinstance(result, BaseException) else result for result in results]

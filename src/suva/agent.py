"""Typed model calls: an agent is goal-oriented instructions, a typed input, a typed output and curated examples.

DETAILS >>>
The model is any OpenAI-compatible endpoint, set by LLM_NAME, LLM_BASE_URL and LLM_API_KEY (environment or
`.env`): Apertus through the Keera gateway in the final solution.
LLM_OUTPUT_MODE selects how the output schema reaches the model: `native` (JSON schema), `tool` or `prompted`.
A judge (an agent that scores the output of other agents) uses JUDGE_LLM_NAME, JUDGE_LLM_BASE_URL, JUDGE_LLM_API_KEY
and JUDGE_LLM_OUTPUT_MODE when JUDGE_LLM_NAME is set, so one fixed judge scores the outputs of every model.
Answers are cached by model, instructions, examples and input, so a re-run costs nothing. Each new call adds
its tokens and cost to a ledger, and no call starts once the ledger reaches LLM_BUDGET_USD.
When SUVA_LANGFUSE_HOST, SUVA_LANGFUSE_PUBLIC_KEY and SUVA_LANGFUSE_SECRET_KEY are set, every call is traced to
Langfuse through OpenTelemetry (`make up` starts a local Langfuse). The prefix keeps them apart from LANGFUSE_*
variables that a shell may export for another Langfuse. Without them, nothing is traced. A run
of many inputs is one Langfuse session, each input is one trace named after the agent, and its label (for example
the case number) is trace metadata.
"""

import asyncio
import atexit
import hashlib
import json
import os
import ssl
from base64 import b64encode
from collections.abc import Sequence
from contextlib import nullcontext
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime
from functools import cache
from pathlib import Path
from typing import Final

import httpx2
from openai import AsyncOpenAI, DefaultAsyncHttpxClient
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from pydantic import BaseModel
from pydantic_ai import Agent as PydanticAgent
from pydantic_ai import NativeOutput, PromptedOutput, ToolOutput
from pydantic_ai.models.instrumented import InstrumentationSettings
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

DATA: Final = Path("data/llm")
TIMEOUT_S: Final = 300.0
# Token counts of the HTTP responses of the current call. The endpoint reports them as `usage`; reading them from
# the response works for every OpenAI-compatible endpoint, also for model names that pydantic-ai does not know.
_CALL_TOKENS: ContextVar[list[tuple[int, int]]] = ContextVar("_CALL_TOKENS")


def load_env(path: Path = Path(".env")) -> None:
    """Set the variables of a `.env` file that the environment does not set already."""
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            name, sep, value = line.partition("=")
            if sep and not name.lstrip().startswith("#"):
                os.environ.setdefault(name.strip(), value.strip())


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    usd: float


class Ledger:
    """Token usage and cost of all model calls, with a budget."""

    def __init__(self, path: Path, budget_usd: float, price_input: float, price_output: float) -> None:
        self.path, self.budget_usd = path, budget_usd
        self.price_input, self.price_output = price_input, price_output

    @classmethod
    def from_env(cls) -> "Ledger":
        return cls(
            DATA / "ledger.jsonl",
            float(os.environ.get("LLM_BUDGET_USD", "5")),
            float(os.environ.get("LLM_PRICE_INPUT", "0")),
            float(os.environ.get("LLM_PRICE_OUTPUT", "0")),
        )

    def spent_usd(self) -> float:
        if not self.path.exists():
            return 0.0
        return sum(json.loads(line)["usd"] for line in self.path.read_text(encoding="utf-8").splitlines())

    def check(self) -> None:
        if self.spent_usd() >= self.budget_usd:
            raise RuntimeError(f"model budget of {self.budget_usd} USD is spent (ledger {self.path})")

    def record(self, agent: str, model: str, input_tokens: int, output_tokens: int) -> Usage:
        usd = (input_tokens * self.price_input + output_tokens * self.price_output) / 1_000_000
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as ledger:
            entry = {"agent": agent, "model": model, "input_tokens": input_tokens, "output_tokens": output_tokens}
            ledger.write(json.dumps(entry | {"usd": usd}) + "\n")
        return Usage(input_tokens, output_tokens, usd)


@dataclass(frozen=True)
class Agent[InputT: BaseModel, OutputT: BaseModel]:
    """One model task. The output model defines the answer format, so the instructions never describe it."""

    name: str
    instructions: str
    output_type: type[OutputT]
    examples: Sequence[tuple[InputT, OutputT]] = field(default_factory=tuple)
    judge: bool = False

    def prompt(self) -> str:
        """Instructions plus the curated examples, each a typed input and its ideal output."""
        examples = "\n\n".join(
            f"<example>\n<input>\n{given.model_dump_json(indent=1)}\n</input>\n"
            f"<output>\n{ideal.model_dump_json(indent=1)}\n</output>\n</example>"
            for given, ideal in self.examples
        )
        return f"{self.instructions}\n\n<examples>\n{examples}\n</examples>" if examples else self.instructions

    async def run(self, given: InputT, label: str = "") -> OutputT:
        return (await self.run_many([given], labels=[label]))[0]

    async def run_many(
        self, inputs: Sequence[InputT], labels: Sequence[str] = (), session: str = "", concurrency: int = 8
    ) -> list[OutputT]:
        """Answer each input, from the cache when possible, with at most `concurrency` calls at a time.

        `labels` name the inputs in the traces (for example the case number); `session` groups the run.
        """
        load_env()
        prefix = "JUDGE_LLM_" if self.judge and os.environ.get("JUDGE_LLM_NAME") else "LLM_"
        model_name = os.environ[f"{prefix}NAME"]
        prompt = self.prompt()
        cache = DATA / "cache" / self.name
        cache.mkdir(parents=True, exist_ok=True)
        ledger = Ledger.from_env()
        agent = PydanticAgent(
            _model(model_name, os.environ[f"{prefix}BASE_URL"], os.environ[f"{prefix}API_KEY"]),
            name=self.name,
            instructions=prompt,
            output_type=_output(self.output_type, os.environ.get(f"{prefix}OUTPUT_MODE", "native")),
            retries=2,
            instrument=_instrumentation(provider) if (provider := tracer_provider()) else False,
        )
        gate = asyncio.Semaphore(concurrency)
        tracer = provider.get_tracer("suva") if provider else None
        session = session or f"{self.name} {datetime.now():%Y-%m-%d %H:%M:%S}"

        async def answer(given: InputT, label: str) -> OutputT:
            text = given.model_dump_json(indent=1)
            key = hashlib.sha256(f"{model_name}\n{prompt}\n{text}".encode()).hexdigest()[:24]
            cached = cache / f"{key}.json"
            if cached.exists():
                return self.output_type.model_validate_json(cached.read_text(encoding="utf-8"))
            async with gate:
                ledger.check()
                tokens = _CALL_TOKENS.set([])
                trace = (
                    tracer.start_as_current_span(
                        self.name,
                        attributes={
                            "langfuse.trace.name": self.name,
                            "langfuse.session.id": session,
                            "langfuse.trace.tags": [self.name, model_name],
                            "langfuse.trace.metadata.label": label,
                            "langfuse.trace.metadata.cache_key": key,
                        },
                    )
                    if tracer
                    else nullcontext()
                )
                try:
                    with trace:
                        result = await agent.run(f"<input>\n{text}\n</input>")
                    counts = _CALL_TOKENS.get()
                finally:
                    _CALL_TOKENS.reset(tokens)
            ledger.record(self.name, model_name, sum(i for i, _ in counts), sum(o for _, o in counts))
            cached.write_text(result.output.model_dump_json(indent=1), encoding="utf-8")
            return result.output

        try:
            names = list(labels) or [""] * len(inputs)
            return list(
                await asyncio.gather(*(answer(given, label) for given, label in zip(inputs, names, strict=True)))
            )
        finally:
            if provider:
                provider.force_flush()


@cache
def tracer_provider() -> TracerProvider | None:
    """OpenTelemetry export to Langfuse when its settings are present."""
    host, public, secret = (os.environ.get(f"SUVA_LANGFUSE_{name}") for name in ("HOST", "PUBLIC_KEY", "SECRET_KEY"))
    if not (host and public and secret):
        return None
    exporter = OTLPSpanExporter(
        endpoint=f"{host.rstrip('/')}/api/public/otel/v1/traces",
        headers={"Authorization": "Basic " + b64encode(f"{public}:{secret}".encode()).decode()},
    )
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(exporter))
    atexit.register(provider.shutdown)
    return provider


@cache
def _instrumentation(provider: TracerProvider) -> InstrumentationSettings:
    return InstrumentationSettings(tracer_provider=provider)


def _model(name: str, base_url: str, api_key: str) -> OpenAIChatModel:
    context = ssl.create_default_context()
    context.set_ecdh_curve("prime256v1")  # Some endpoints drop TLS handshakes that offer the hybrid ML-KEM key share.
    client = AsyncOpenAI(
        base_url=base_url,
        api_key=api_key,
        http_client=DefaultAsyncHttpxClient(
            verify=context, timeout=TIMEOUT_S, event_hooks={"response": [_count_tokens]}
        ),
        max_retries=3,
    )
    return OpenAIChatModel(name, provider=OpenAIProvider(openai_client=client))


async def _count_tokens(response: httpx2.Response) -> None:
    if (counts := _CALL_TOKENS.get(None)) is None or response.status_code != 200:
        return
    usage = json.loads(await response.aread()).get("usage") or {}
    counts.append((usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)))


def _output[OutputT: BaseModel](output_type: type[OutputT], mode: str):
    return {"native": NativeOutput, "tool": ToolOutput, "prompted": PromptedOutput}[mode](output_type)

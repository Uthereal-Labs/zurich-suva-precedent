# The API: Python with the locked dependencies and the FX harness runner, migrations at start.

# FX runs the harnesses (the app assistant). Build the revision that the Makefile pins (FX_REVISION).
FROM debian:bookworm-slim AS fx
ARG FX_REVISION
ARG ZIG_VERSION=0.17.0
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl git xz-utils \
    && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL "https://ziglang.org/download/${ZIG_VERSION}/zig-$(uname -m)-linux-${ZIG_VERSION}.tar.xz" \
    | tar -xJ -C /opt && mv /opt/zig-* /opt/zig
RUN git clone https://github.com/Uthereal-Labs/fx.git /fx && git -C /fx checkout -q "${FX_REVISION:?}"
# Baseline CPU: the image must run on any server of the architecture, not only on the CPU that built it.
RUN cd /fx && /opt/zig/zig build -Doptimize=ReleaseSafe -Dcpu=baseline

FROM python:3.12.12-slim-bookworm
COPY --from=fx /fx/zig-out/bin/fx /usr/local/bin/fx
COPY --from=ghcr.io/astral-sh/uv:0.9.30 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/app/.venv PATH="/app/.venv/bin:$PATH" FX_BIN=/usr/local/bin/fx
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
COPY judgements ./judgements
COPY docs/data-map.json ./docs/data-map.json
RUN uv sync --frozen --no-dev
EXPOSE 8800
CMD ["sh", "-c", "python -m suva.db upgrade && uvicorn suva.api.app:app --host 0.0.0.0 --port 8800"]

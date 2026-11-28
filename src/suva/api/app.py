"""The API of the Suva app: the pipeline data of each quarter for the web app.

Usage: uvicorn suva.api.app:app --reload   (make api)
"""

import os
import threading
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from suva import lawwatch
from suva.api.dependencies import get_jobs, get_turns
from suva.api.errors import APIError, ErrorOutput, handle_api_error
from suva.api.routers import annotations, assistant, decisions, health, jobs, quarters, rules, rulings, trends
from suva.db import engine

PREFIX = "/api"
ROUTERS = (
    quarters.router,
    rulings.router,
    decisions.router,
    annotations.router,
    rules.router,
    jobs.router,
    assistant.router,
    trends.router,
    health.router,
)


async def handle_validation_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    body = ErrorOutput(code="invalid_request", message=str(error.errors()))
    return JSONResponse(body.model_dump(mode="json"), status_code=422)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """A job or an assistant turn that was running when the API stopped cannot end: mark it failed. With
    SUVA_LAW_WATCH=on, refresh the law watch now and every day (suva.lawwatch)."""
    app.dependency_overrides.get(get_jobs, get_jobs)().fail_unfinished()
    app.dependency_overrides.get(get_turns, get_turns)().fail_unfinished()
    stop = threading.Event()
    if os.environ.get("SUVA_LAW_WATCH") == "on":
        threading.Thread(target=lawwatch.refresh_daily, args=(engine(), stop), name="law-watch", daemon=True).start()
    yield
    stop.set()


def create_app() -> FastAPI:
    app = FastAPI(
        lifespan=lifespan,
        title="Suva case-law radar",
        version="1.0.0",
        description="Federal Supreme Court rulings for Suva's legal experts: shortlist, reasons, summaries.",
    )
    app.add_exception_handler(APIError, handle_api_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    for router in ROUTERS:
        app.include_router(router, prefix=PREFIX)
    return app


app = create_app()

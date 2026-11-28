"""Coded API errors: the web app shows the text for the code, never the raw message.

DETAILS >>>
Every error body is `{"code", "message"}`. The codes are a `Literal`, and each route lists its error responses with
`responses(...)`, so the codes reach the OpenAPI spec and the generated TypeScript types as a union.
"""

from typing import Literal

from fastapi import Request
from fastapi.responses import JSONResponse

from suva.api.models import APIOutput

ErrorCode = Literal[
    "quarter_not_found",
    "ruling_not_found",
    "event_not_found",
    "annotation_not_found",
    "job_not_found",
    "turn_not_found",
    "invalid_request",
]


class ErrorOutput(APIOutput):
    code: ErrorCode
    message: str


class APIError(Exception):
    def __init__(self, status: int, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def responses(*statuses: int) -> dict[int | str, dict]:
    """The error responses of a route, for the spec."""
    return {status: {"model": ErrorOutput} for status in statuses}


async def handle_api_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, APIError)
    body = ErrorOutput(code=error.code, message=error.message)
    return JSONResponse(body.model_dump(mode="json"), status_code=error.status)

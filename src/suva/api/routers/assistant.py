"""The app assistant: ask a question, follow the turn live, read its transcript."""

import time
from collections.abc import Iterator
from typing import Annotated, Final

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from suva.api.assistant import Turns, read_steps
from suva.api.dependencies import get_turns
from suva.api.errors import APIError, responses
from suva.api.models import StepOutput, TranscriptEntry, TurnInput, TurnOutput

router = APIRouter(prefix="/assistant", tags=["assistant"])
TurnsDep = Annotated[Turns, Depends(get_turns)]
POLL_S: Final = 0.5
STREAM_LIMIT_S: Final = 600


def found(turn: TurnOutput | None, turn_id: int) -> TurnOutput:
    if turn is None:
        raise APIError(404, "turn_not_found", f"No assistant turn {turn_id}.")
    return turn


@router.post("/turns", operation_id="askAssistant", status_code=201, responses=responses(422))
def ask(turn: TurnInput, turns: TurnsDep) -> TurnOutput:
    """Start a turn. Follow it with `followTurn` (live steps) or `getTurn`."""
    return turns.start(turn)


@router.get("/turns/{turn_id}", operation_id="getTurn", responses=responses(404, 422))
def get_turn(turn_id: int, turns: TurnsDep) -> TurnOutput:
    """A turn with its steps so far and, when it has ended, its answer."""
    return found(turns.get(turn_id), turn_id)


@router.get(
    "/turns/{turn_id}/events",
    operation_id="followTurn",
    response_class=StreamingResponse,
    responses={
        200: {
            "content": {"text/event-stream": {}},
            "description": "`step` events (StepOutput), then one `turn` event (TurnOutput).",
        }
    }
    | responses(404, 422),
)
def follow_turn(turn_id: int, turns: TurnsDep) -> StreamingResponse:
    """Server-sent events: each tool call as it ends (`step`), then the ended turn (`turn`)."""
    found(turns.get(turn_id), turn_id)

    def events() -> Iterator[str]:
        sent, deadline = 0, time.monotonic() + STREAM_LIMIT_S
        while time.monotonic() < deadline:
            turn = found(turns.get(turn_id), turn_id)
            steps: list[StepOutput] = turn.steps if turn.status != "running" else read_steps(turn_id)
            for step in steps[sent:]:
                yield f"event: step\ndata: {step.model_dump_json()}\n\n"
            sent = len(steps)
            if turn.status != "running":
                yield f"event: turn\ndata: {turn.model_dump_json()}\n\n"
                return
            time.sleep(POLL_S)

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@router.get("/turns/{turn_id}/transcript", operation_id="getTurnTranscript", responses=responses(404, 422))
def get_transcript(turn_id: int, turns: TurnsDep) -> list[TranscriptEntry]:
    """The FX session of an ended turn: the input, the model's messages, each tool call and result. For debugging."""
    if (transcript := turns.transcript(turn_id)) is None:
        raise APIError(404, "turn_not_found", f"No assistant turn {turn_id}.")
    return transcript

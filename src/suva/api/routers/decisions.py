"""The decisions of the experts: grade, summary edits, approval, requests, and their history."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from suva.api.dependencies import get_repository, get_store
from suva.api.errors import APIError, responses
from suva.api.models import DecisionOutput, EventInput, ResetOutput
from suva.api.repository import Repository, case_id
from suva.api.store import Store

router = APIRouter(tags=["decisions"])
RepositoryDep = Annotated[Repository, Depends(get_repository)]
StoreDep = Annotated[Store, Depends(get_store)]


def case_of(ruling_id: str, repository: Repository) -> str:
    if (case := repository.case_of(ruling_id)) is None:
        raise APIError(404, "ruling_not_found", f"No ruling {ruling_id}.")
    return case


@router.get("/decisions", operation_id="listDecisions")
def list_decisions(store: StoreDep) -> list[DecisionOutput]:
    """The current decision of every ruling that an expert changed."""
    return [store.fold(case, case_id(case), history) for case, history in store.events().items()]


@router.get("/rulings/{ruling_id}/decision", operation_id="getDecision", responses=responses(404, 422))
def get_decision(ruling_id: str, repository: RepositoryDep, store: StoreDep) -> DecisionOutput:
    """The current decision of one ruling with its history."""
    case = case_of(ruling_id, repository)
    return store.fold(case, ruling_id, store.events().get(case, []))


@router.post("/rulings/{ruling_id}/events", operation_id="recordEvent", status_code=201, responses=responses(404, 422))
def record_event(ruling_id: str, event: EventInput, repository: RepositoryDep, store: StoreDep) -> DecisionOutput:
    """Record one decision of an expert; returns the new state of the ruling."""
    case = case_of(ruling_id, repository)
    store.record(case, event)
    return store.fold(case, ruling_id, store.events().get(case, []))


@router.post("/decisions/reset", operation_id="resetDecisions", status_code=201)
def reset_decisions(store: StoreDep) -> ResetOutput:
    """Set every ruling back to the grade of the system. Undo it with the returned event."""
    return ResetOutput(event_id=store.record(None))


@router.delete("/events/{event_id}", operation_id="undoEvent", status_code=204, responses=responses(404, 422))
def undo_event(event_id: int, store: StoreDep) -> Response:
    """Undo one event (also a reset)."""
    if not store.undo(event_id):
        raise APIError(404, "event_not_found", f"No active event {event_id}.")
    return Response(status_code=204)

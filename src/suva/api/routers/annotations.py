"""The highlights and comments of the experts on the original ruling. They are shared: every expert sees them."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from suva.api.dependencies import get_repository, get_store
from suva.api.errors import APIError, responses
from suva.api.models import AnnotationInput, AnnotationOutput
from suva.api.repository import Repository
from suva.api.routers.decisions import case_of
from suva.api.store import Store

router = APIRouter(tags=["annotations"])
RepositoryDep = Annotated[Repository, Depends(get_repository)]
StoreDep = Annotated[Store, Depends(get_store)]


@router.get("/rulings/{ruling_id}/annotations", operation_id="listAnnotations", responses=responses(404, 422))
def list_annotations(ruling_id: str, repository: RepositoryDep, store: StoreDep) -> list[AnnotationOutput]:
    """The highlights and comments of a ruling, oldest first."""
    return store.annotations(case_of(ruling_id, repository))


@router.post(
    "/rulings/{ruling_id}/annotations", operation_id="addAnnotation", status_code=201, responses=responses(404, 422)
)
def add_annotation(
    ruling_id: str, annotation: AnnotationInput, repository: RepositoryDep, store: StoreDep
) -> list[AnnotationOutput]:
    """Save a highlight or a comment; returns all of the ruling."""
    case = case_of(ruling_id, repository)
    store.annotate(case, annotation)
    return store.annotations(case)


@router.delete(
    "/annotations/{annotation_id}", operation_id="deleteAnnotation", status_code=204, responses=responses(404, 422)
)
def delete_annotation(annotation_id: int, store: StoreDep) -> Response:
    if not store.undo(annotation_id, annotation=True):
        raise APIError(404, "annotation_not_found", f"No annotation {annotation_id}.")
    return Response(status_code=204)

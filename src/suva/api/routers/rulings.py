"""One ruling in full."""

from typing import Annotated

from fastapi import APIRouter, Depends

from suva.api.dependencies import get_repository
from suva.api.errors import APIError, responses
from suva.api.models import RulingDetail
from suva.api.repository import Repository

router = APIRouter(prefix="/rulings", tags=["rulings"])
RepositoryDep = Annotated[Repository, Depends(get_repository)]


@router.get("/{ruling_id}", operation_id="getRuling", responses=responses(404, 422))
def get_ruling(ruling_id: str, repository: RepositoryDep) -> RulingDetail:
    """A ruling with its text, assessment, triage check, Knowledge objects and summaries. `ruling_id` is the
    case number with "-" for "/" ("8C_104-2024")."""
    if (detail := repository.detail(ruling_id)) is None:
        raise APIError(404, "ruling_not_found", f"No ruling {ruling_id}.")
    return detail

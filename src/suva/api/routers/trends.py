"""The case-law trends over every quarter of the corpus."""

from typing import Annotated

from fastapi import APIRouter, Depends

from suva.api.dependencies import get_repository
from suva.api.models import TrendsOutput
from suva.api.repository import Repository

router = APIRouter(prefix="/trends", tags=["trends"])
RepositoryDep = Annotated[Repository, Depends(get_repository)]


@router.get("", operation_id="getTrends")
def get_trends(repository: RepositoryDep) -> TrendsOutput:
    """Suva's results, growing topics, rejected medical evidence and reversals (suva.trends)."""
    return repository.trends()

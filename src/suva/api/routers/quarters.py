"""The quarters and what the app shows of a quarter: its rulings, the bger.ch lists."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends

from suva.api.dependencies import get_repository
from suva.api.errors import APIError, responses
from suva.api.models import DayCheck, LawWatchOutput, LegalRule, QuarterOutput, RulingRow
from suva.api.repository import Repository

router = APIRouter(prefix="/quarters", tags=["quarters"])
RepositoryDep = Annotated[Repository, Depends(get_repository)]


def known_quarter(quarter_id: str, repository: Repository) -> str:
    if quarter_id not in repository.quarter_ids():
        raise APIError(404, "quarter_not_found", f"No data for quarter {quarter_id}.")
    return quarter_id


@router.get("", operation_id="listQuarters")
def list_quarters(repository: RepositoryDep) -> list[QuarterOutput]:
    """The quarters with a shortlist, newest first."""
    return [repository.quarter_output(quarter_id) for quarter_id in repository.quarter_ids()]


@router.get("/{quarter_id}/rulings", operation_id="listRulings", responses=responses(404, 422))
def list_rulings(quarter_id: str, repository: RepositoryDep) -> list[RulingRow]:
    """Every ruling of the quarter: the submitted list in its order, then review, then excluded."""
    return repository.rows(known_quarter(quarter_id, repository))


@router.get("/{quarter_id}/reconciliation", operation_id="listDayChecks", responses=responses(404, 422))
def list_day_checks(quarter_id: str, repository: RepositoryDep) -> list[DayCheck]:
    """Each bger.ch daily list that names rulings of the quarter, against the rulings in the database."""
    return repository.reconciliation(known_quarter(quarter_id, repository))


@router.get("/{quarter_id}/legal-rules", operation_id="listLegalRules", responses=responses(404, 422))
def list_legal_rules(quarter_id: str, repository: RepositoryDep) -> list[LegalRule]:
    """The rules of law that the rulings of the quarter state (Knowledge objects), the newest ruling first."""
    return repository.legal_rules(known_quarter(quarter_id, repository))


@router.get("/{quarter_id}/law-watch", operation_id="getLawWatch", responses=responses(404, 422))
def get_law_watch(quarter_id: str, repository: RepositoryDep) -> LawWatchOutput:
    """The watched acts in force, their recent changes (Fedlex) and the upcoming changes (Fedlex, Federal Assembly)."""
    known_quarter(quarter_id, repository)
    return repository.law_watch(date.today())

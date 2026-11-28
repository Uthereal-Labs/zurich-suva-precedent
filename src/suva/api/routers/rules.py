"""The rules of the grade that the app explains and that an expert tries out and saves, with their measures on
Suva's lists. A save changes the grades of all rulings for all experts."""

from typing import Annotated

from fastapi import APIRouter, Depends

from suva.api.dependencies import get_repository, get_store
from suva.api.errors import responses
from suva.api.models import RuleFeature, RulesInput, RulesOutput
from suva.api.repository import Repository
from suva.api.store import Store
from suva.relevance import AGENT_WEIGHT
from suva.shortlist import FEATURE_CAP

router = APIRouter(prefix="/rules", tags=["rules"])
RepositoryDep = Annotated[Repository, Depends(get_repository)]
StoreDep = Annotated[Store, Depends(get_store)]


@router.get("", operation_id="getRules")
def get_rules(repository: RepositoryDep) -> RulesOutput:
    """The features and their points, the thresholds, and the measures on the labelled quarters."""
    rules = repository.rules()
    measures, exclusions, branches = repository.rule_measures()
    return RulesOutput(
        features=[RuleFeature(name=name, points=points) for name, points in rules.features.items()],
        cut_off=rules.cut_off,
        review_from=rules.review_from,
        saved=rules.saved,
        score_scale=1.0 + AGENT_WEIGHT,
        feature_cap=FEATURE_CAP,
        agent_weight=AGENT_WEIGHT,
        measures=measures,
        exclusions=exclusions,
        branches=branches,
    )


@router.put("", operation_id="saveRules", responses=responses(422))
def save_rules(rules: RulesInput, repository: RepositoryDep, store: StoreDep) -> RulesOutput:
    """Save the points of the features and the thresholds: the grades of all rulings follow them."""
    store.save_rules(rules)
    return get_rules(repository)


@router.delete("", operation_id="resetRules")
def reset_rules(repository: RepositoryDep, store: StoreDep) -> RulesOutput:
    """Go back to the rules of the pipeline."""
    store.reset_rules()
    return get_rules(repository)

"""Shared dependencies of the routes."""

from suva.api.assistant import Turns
from suva.api.jobs import Jobs
from suva.api.repository import Repository
from suva.api.store import Store
from suva.db import engine


def get_repository() -> Repository:
    """Read access to the database (SUVA_DATABASE_URL)."""
    return Repository(engine())


def get_store() -> Store:
    """The decisions of the experts in the database (SUVA_DATABASE_URL)."""
    return Store(engine())


def get_jobs() -> Jobs:
    """Work of the pipeline on one ruling (suva.api.jobs)."""
    return Jobs(engine())


def get_turns() -> Turns:
    """The turns of the app assistant (suva.api.assistant)."""
    return Turns(engine())

"""The health of the API: it answers, and the database answers."""

from fastapi import APIRouter
from sqlalchemy import text

from suva.api.models import HealthOutput
from suva.db import engine

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", operation_id="getHealth")
def get_health() -> HealthOutput:
    """`ok` when the database answers; the container checks and a monitor call it."""
    with engine().connect() as connection:
        connection.execute(text("SELECT 1"))
    return HealthOutput(status="ok")

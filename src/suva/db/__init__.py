"""The Postgres database of the app (schema, engine, migrations, loading of the pipeline files).

DETAILS >>>
SUVA_DATABASE_URL selects the database. The default is the local Postgres of compose.yaml (`make db`).

Usage: python -m suva.db upgrade             (apply the migrations)
       python -m suva.db revision "message"  (write a migration from the changes of suva.db.schema)
"""

import os
import sys
from functools import cache
from pathlib import Path
from typing import Final

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine

DEFAULT_URL: Final = "postgresql+psycopg://suva:suva@localhost:5432/suva"


def database_url() -> str:
    return os.environ.get("SUVA_DATABASE_URL", DEFAULT_URL)


@cache
def engine() -> Engine:
    return create_engine(database_url(), pool_pre_ping=True)


def alembic_config(url: str) -> Config:
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    config.set_main_option("sqlalchemy.url", url)
    return config


def upgrade(url: str) -> None:
    command.upgrade(alembic_config(url), "head")


def main() -> None:
    match sys.argv[1:]:
        case ["upgrade"]:
            upgrade(database_url())
        case ["revision", message]:
            command.revision(alembic_config(database_url()), message=message, autogenerate=True)
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

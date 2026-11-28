import os
from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, text

from suva.db import upgrade
from suva.db.schema import Base


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """A Postgres for the tests: SUVA_TEST_DATABASE_URL when set (fast reruns), else a fresh container."""
    if url := os.environ.get("SUVA_TEST_DATABASE_URL"):
        yield url
        return
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer("postgres:17.6", driver="psycopg") as container:
        yield container.get_connection_url()


@pytest.fixture
def db(database_url: str) -> Iterator[Engine]:
    """An empty database with the current schema (from the migrations)."""
    upgrade(database_url)
    engine = create_engine(database_url)
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    yield engine
    engine.dispose()

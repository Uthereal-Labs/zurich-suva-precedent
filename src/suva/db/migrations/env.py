"""Alembic environment: runs the migrations online against the configured database."""

from alembic import context
from sqlalchemy import create_engine

from suva.db.schema import Base

url = context.config.get_main_option("sqlalchemy.url") or ""
with create_engine(url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()

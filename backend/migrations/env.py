"""Alembic runs this file for every migration command."""

from logging.config import fileConfig
from typing import Any, Literal

from alembic import context
from alembic.autogenerate.api import AutogenContext

from payment_monitor.db import make_engine
from payment_monitor.models import Base, UTCDateTime
from payment_monitor.settings import get_settings

config = context.config

# Set up logging from alembic.ini (skipped when tests call Alembic directly).
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def database_url() -> str:
    # Tests pass their own URL; everyone else uses DATABASE_URL from settings.
    return config.get_main_option("sqlalchemy.url") or get_settings().database_url


def render_item(
    type_: str, obj: Any, autogen_context: AutogenContext
) -> str | Literal[False]:
    # Write our UTCDateTime as a plain DateTime in migration files, so old
    # migrations never depend on app code that may change later.
    if type_ == "type" and isinstance(obj, UTCDateTime):
        return "sa.DateTime()"
    return False  # everything else: Alembic's default


def run_migrations_offline() -> None:
    """Print the SQL instead of running it (`alembic upgrade head --sql`)."""
    context.configure(
        url=database_url(),
        target_metadata=Base.metadata,
        literal_binds=True,
        render_as_batch=True,
        render_item=render_item,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = make_engine(database_url())
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            # SQLite can't alter most things in place; batch mode copies the
            # table instead. Needed for future migrations that change columns.
            render_as_batch=True,
            render_item=render_item,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

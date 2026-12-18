"""The `payment-monitor` command (see [project.scripts] in pyproject.toml).

uv run payment-monitor seed --seed 42
"""

import argparse
import sys
from collections.abc import Sequence

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from payment_monitor.countries import load_countries
from payment_monitor.db import make_engine
from payment_monitor.seed import seed_database
from payment_monitor.settings import Settings


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="payment-monitor", description="Payment Monitor developer tools."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    seed_parser = commands.add_parser(
        "seed", help="replace ALL data with repeatable demo data"
    )
    seed_parser.add_argument(
        "--seed", type=int, default=42, help="same seed, same data (default: 42)"
    )

    args = parser.parse_args(argv)
    if args.command == "seed":
        return run_seed(args.seed)
    return 2  # not reached: argparse already rejects unknown commands


def run_seed(seed: int) -> int:
    settings = Settings()
    engine = make_engine(settings.database_url)
    try:
        if not inspect(engine).has_table("transactions"):
            print(
                "The database has no tables yet. First run:  "
                "uv run alembic upgrade head",
                file=sys.stderr,
            )
            return 1

        with Session(engine) as session:
            summary = seed_database(session, load_countries(), seed)
            session.commit()
    finally:
        engine.dispose()

    print(
        f"Seeded {summary.users} users, {summary.accounts} accounts and "
        f"{summary.transactions} transactions (seed {seed})."
    )
    return 0

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Engine, select
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from payment_monitor.db import make_engine
from payment_monitor.models import (
    Account,
    Base,
    Direction,
    Status,
    Transaction,
    User,
)
from payment_monitor.settings import Settings

BACKEND_DIR = Path(__file__).resolve().parents[1]


# --- Fixtures: a fresh database for every test, never the real one ------------


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    db_engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(db_engine)
    yield db_engine
    db_engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as db_session:
        yield db_session


@pytest.fixture
def account(session: Session) -> Account:
    """Ravi and his UPI account, saved, so transactions have something to use."""
    ravi = User(name="Ravi", home_country="SG", home_currency="SGD")
    session.add(ravi)
    session.flush()  # sends the INSERT, which gives ravi an id

    upi = Account(
        user_id=ravi.id,
        country="IN",
        currency="INR",
        payment_method="upi",
        display_label="UPI •• ravi@",
    )
    session.add(upi)
    session.flush()
    return upi


def make_transaction(account: Account, **changes: object) -> Transaction:
    """A valid transaction (the PRD's Chai Point example). Tests change one field."""
    fields: dict[str, object] = {
        "user_id": account.user_id,
        "account_id": account.id,
        "amount_minor": 25050,
        "currency": "INR",
        "direction": Direction.DEBIT,
        "merchant_name": "Chai Point",
        "category": "food_and_drink",
        "status": Status.SUCCESS,
        "occurred_at": datetime(2026, 11, 30, 3, 15, tzinfo=UTC),
        "country": "IN",
        "city": "Bengaluru",
        "lat": 12.9716,
        "lng": 77.5946,
    }
    fields.update(changes)
    return Transaction(**fields)


def read_only_transaction(engine: Engine) -> Transaction:
    # A brand-new session, so the data really comes from the database file.
    with Session(engine) as fresh:
        return fresh.scalars(select(Transaction)).one()


# --- Saving and reading ------------------------------------------------------


def test_saves_and_reads_back_a_transaction(
    engine: Engine, session: Session, account: Account
) -> None:
    session.add(make_transaction(account))
    session.commit()

    saved = read_only_transaction(engine)
    assert saved.amount_minor == 25050
    assert saved.currency == "INR"
    assert saved.direction is Direction.DEBIT
    assert saved.status is Status.SUCCESS
    assert saved.city == "Bengaluru"


def test_times_are_stored_in_utc(
    engine: Engine, session: Session, account: Account
) -> None:
    # 08:45 in India is 03:15 UTC (India is UTC+5:30).
    india_time = datetime(2026, 11, 30, 8, 45, tzinfo=ZoneInfo("Asia/Kolkata"))
    session.add(make_transaction(account, occurred_at=india_time))
    session.commit()

    saved = read_only_transaction(engine)
    assert saved.occurred_at == datetime(2026, 11, 30, 3, 15, tzinfo=UTC)
    assert saved.occurred_at.tzinfo is UTC


# --- The database refuses bad rows -------------------------------------------


def test_rejects_time_without_time_zone(session: Session, account: Account) -> None:
    naive = datetime(2026, 11, 30, 3, 15)  # no tzinfo: which 03:15?
    session.add(make_transaction(account, occurred_at=naive))
    with pytest.raises(StatementError, match="time zone"):
        session.commit()


@pytest.mark.parametrize("amount", [0, -100])
def test_rejects_non_positive_amounts(
    session: Session, account: Account, amount: int
) -> None:
    session.add(make_transaction(account, amount_minor=amount))
    with pytest.raises(IntegrityError):
        session.commit()


@pytest.mark.parametrize(
    ("field", "value"), [("direction", "sideways"), ("status", "refunded")]
)
def test_rejects_unknown_direction_or_status(
    session: Session, account: Account, field: str, value: str
) -> None:
    session.add(make_transaction(account, **{field: value}))
    with pytest.raises(IntegrityError):
        session.commit()


def test_rejects_transaction_for_unknown_user(
    session: Session, account: Account
) -> None:
    # Only works because make_engine turns on SQLite's foreign keys.
    session.add(make_transaction(account, user_id=999))
    with pytest.raises(IntegrityError):
        session.commit()


# --- Migrations ----------------------------------------------------------------


def test_migrations_match_models(tmp_path: Path) -> None:
    """Running every migration gives the same tables as the models describe.

    Fails if you change models.py but forget to create a migration.
    """
    url = f"sqlite:///{tmp_path / 'migrated.db'}"
    config = Config()
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")

    engine = make_engine(url)
    with engine.connect() as connection:
        differences = compare_metadata(
            MigrationContext.configure(connection), Base.metadata
        )
    engine.dispose()
    assert differences == []


# --- Settings ------------------------------------------------------------------


def test_database_url_comes_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", "sqlite:///elsewhere.db")
    assert Settings().database_url == "sqlite:///elsewhere.db"

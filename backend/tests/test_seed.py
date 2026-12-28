from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from payment_monitor.cli import main
from payment_monitor.countries import CountryConfig, load_countries
from payment_monitor.db import make_engine
from payment_monitor.models import Account, Base, Direction, Status, Transaction, User
from payment_monitor.seed import DAYS, END, seed_database

CONFIG = load_countries()

Row = tuple[object, ...]


def snapshot(session: Session) -> list[Row]:
    """Every transaction as a plain tuple, in id order, for comparing runs."""
    transactions = session.scalars(select(Transaction).order_by(Transaction.id))
    return [
        (
            t.id,
            t.user_id,
            t.account_id,
            t.amount_minor,
            t.currency,
            t.direction,
            t.merchant_name,
            t.category,
            t.status,
            t.occurred_at,
            t.country,
            t.city,
            t.lat,
            t.lng,
        )
        for t in transactions
    ]


def seed_new_database(path: Path, seed: int) -> list[Row]:
    """Seed a brand-new database file and return its transactions."""
    engine = make_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed_database(session, CONFIG, seed)
        session.commit()
        rows = snapshot(session)
    engine.dispose()
    return rows


@pytest.fixture
def seeded(session: Session) -> Session:
    """The shared `session` fixture (conftest.py), filled with seed 42."""
    seed_database(session, CONFIG, seed=42)
    session.commit()
    return session


# --- FR-06: the same seed always gives identical rows --------------------------


def test_same_seed_gives_identical_rows(tmp_path: Path) -> None:
    first = seed_new_database(tmp_path / "first.db", seed=42)
    second = seed_new_database(tmp_path / "second.db", seed=42)
    assert first == second
    # Sanity check that real data was made. The expected total is about 510
    # (roughly 2 transactions per person per day for 90 days), so 300 leaves
    # room for randomness.
    assert len(first) > 300


def test_different_seed_gives_different_rows(tmp_path: Path) -> None:
    assert seed_new_database(tmp_path / "a.db", seed=42) != seed_new_database(
        tmp_path / "b.db", seed=7
    )


def test_seeding_twice_replaces_instead_of_duplicating(seeded: Session) -> None:
    before = snapshot(seeded)
    seed_database(seeded, CONFIG, seed=42)
    seeded.commit()
    assert snapshot(seeded) == before
    assert seeded.scalar(select(func.count()).select_from(User)) == 3


# --- The personas --------------------------------------------------------------


def test_creates_the_three_personas(seeded: Session) -> None:
    users = seeded.scalars(select(User).order_by(User.name)).all()
    assert [(u.name, u.home_country, u.home_currency) for u in users] == [
        ("Asha", "IN", "INR"),
        ("Mei", "SG", "SGD"),
        ("Ravi", "SG", "SGD"),
    ]


def countries_spent_in(session: Session, name: str) -> set[str]:
    query = (
        select(Transaction.country)
        .join(User, Transaction.user_id == User.id)
        .where(User.name == name)
        .distinct()
    )
    return set(session.scalars(query))


def test_ravi_spends_in_both_countries(seeded: Session) -> None:
    assert countries_spent_in(seeded, "Ravi") == {"IN", "SG"}
    assert countries_spent_in(seeded, "Asha") == {"IN"}
    assert countries_spent_in(seeded, "Mei") == {"SG"}


# --- Every row follows the rules -----------------------------------------------


def transactions_and_accounts(session: Session) -> list[tuple[Transaction, Account]]:
    query = select(Transaction, Account).join(
        Account, Transaction.account_id == Account.id
    )
    return [(t, a) for t, a in session.execute(query)]


def test_currency_matches_the_country(seeded: Session) -> None:
    for t, account in transactions_and_accounts(seeded):
        assert t.currency == CONFIG.countries[t.country].currency
        assert t.currency == account.currency
        assert t.country == account.country


def test_payment_methods_are_allowed_in_that_country(seeded: Session) -> None:
    for account in seeded.scalars(select(Account)):
        allowed = CONFIG.countries[account.country].payment_methods
        assert account.payment_method in allowed


def test_amounts_are_positive_whole_numbers(seeded: Session) -> None:
    for amount in seeded.scalars(select(Transaction.amount_minor)):
        assert type(amount) is int
        assert amount > 0


def test_dates_fall_inside_the_fixed_window(seeded: Session) -> None:
    # +1 day: 7am in Singapore or India is still the previous day in UTC.
    earliest = END - timedelta(days=DAYS + 1)
    for occurred_at in seeded.scalars(select(Transaction.occurred_at)):
        assert earliest < occurred_at < END


def test_has_the_variety_later_milestones_need(seeded: Session) -> None:
    directions = set(seeded.scalars(select(Transaction.direction).distinct()))
    statuses = set(seeded.scalars(select(Transaction.status).distinct()))
    assert directions == {Direction.DEBIT, Direction.CREDIT}
    assert statuses == {Status.SUCCESS, Status.PENDING, Status.FAILED}


# --- Personas are checked against the config ----------------------------------


def test_rejects_a_payment_method_the_config_does_not_allow(session: Session) -> None:
    # The same config, but India without UPI. Asha pays by UPI, so seeding stops.
    data = CONFIG.model_dump()
    data["countries"]["IN"]["payment_methods"] = ("cash", "card")
    config_without_upi = CountryConfig.model_validate(data)

    with pytest.raises(ValueError, match="'upi' is not allowed in IN"):
        seed_database(session, config_without_upi, seed=42)


def test_rejects_a_category_the_config_does_not_have(session: Session) -> None:
    data = CONFIG.model_dump()
    del data["categories"]["groceries"]
    config_without_groceries = CountryConfig.model_validate(data)

    with pytest.raises(ValueError, match="'groceries' is not in the config"):
        seed_database(session, config_without_groceries, seed=42)


# --- The command ---------------------------------------------------------------


def test_seed_command_fills_the_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = f"sqlite:///{tmp_path / 'cli.db'}"
    engine: Engine = make_engine(url)
    Base.metadata.create_all(engine)
    monkeypatch.setenv("DATABASE_URL", url)

    assert main(["seed", "--seed", "1"]) == 0

    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(User)) == 3
    engine.dispose()


def test_seed_command_explains_a_missing_migration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'empty.db'}")

    assert main(["seed"]) == 1
    assert "alembic upgrade head" in capsys.readouterr().err

"""FR-04: spending by category and payment method, for a day, week or month."""

from collections import Counter
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from payment_monitor.countries import load_countries
from payment_monitor.models import Account, Direction, Status, Transaction, User
from payment_monitor.schemas import Period
from payment_monitor.summary import period_range

CONFIG = load_countries()


@pytest.fixture
def tara(client: TestClient, engine: Engine) -> int:
    """A new user without transactions, so each test knows every amount.

    It needs `client` because that fixture fills the database first.
    """
    accounts = [("IN", "upi"), ("IN", "cash"), ("SG", "paynow"), ("SG", "card")]
    with Session(engine) as session:
        user = User(name="Tara", home_country="SG", home_currency="SGD")
        session.add(user)
        session.flush()  # gives user an id
        session.add_all(
            Account(
                user_id=user.id,
                country=country,
                currency=CONFIG.countries[country].currency,
                payment_method=method,
                display_label=method,
            )
            for country, method in accounts
        )
        session.commit()
        return user.id


def pay(
    engine: Engine,
    user_id: int,
    amount_minor: int,
    country: str,
    method: str,
    local_time: str,
    *,
    category: str = "food_and_drink",
    status: Status = Status.SUCCESS,
    direction: Direction = Direction.DEBIT,
) -> None:
    """Add one transaction at an exact local time, e.g. "2026-10-24 22:34"."""
    zone = ZoneInfo(CONFIG.countries[country].timezone)
    with Session(engine) as session:
        account = session.scalars(
            select(Account).where(
                Account.user_id == user_id,
                Account.country == country,
                Account.payment_method == method,
            )
        ).one()
        session.add(
            Transaction(
                user_id=user_id,
                account_id=account.id,
                amount_minor=amount_minor,
                currency=account.currency,
                direction=direction,
                merchant_name="Test merchant",
                category=category,
                status=status,
                occurred_at=datetime.fromisoformat(local_time).replace(tzinfo=zone),
                country=country,
                city="Test city",
                lat=0.0,
                lng=0.0,
            )
        )
        session.commit()


def get_summary(client: TestClient, user_id: int, **params: str) -> Any:
    response = client.get(f"/api/users/{user_id}/summary", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def totals(summary: Any) -> dict[str, int]:
    """{"INR": 25050, "SGD": 4000}"""
    return {s["total"]["currency"]: s["total"]["minor"] for s in summary["spending"]}


def groups(spending: Any, name: str) -> list[tuple[str, int]]:
    """[("transport", 2500), ("food_and_drink", 1500)]"""
    return [(g["key"], g["amount"]["minor"]) for g in spending[name]]


# --- Which days a period covers -----------------------------------------------


@pytest.mark.parametrize(
    ("period", "day", "first", "last"),
    [
        pytest.param("day", "2026-10-24", "2026-10-24", "2026-10-24", id="day"),
        pytest.param("week", "2026-10-19", "2026-10-19", "2026-10-25", id="monday"),
        pytest.param("week", "2026-10-25", "2026-10-19", "2026-10-25", id="sunday"),
        pytest.param("week", "2026-10-31", "2026-10-26", "2026-11-01", id="two-months"),
        pytest.param("week", "2027-01-01", "2026-12-28", "2027-01-03", id="two-years"),
        pytest.param("month", "2026-10-24", "2026-10-01", "2026-10-31", id="31-days"),
        pytest.param("month", "2027-02-10", "2027-02-01", "2027-02-28", id="february"),
        pytest.param("month", "2028-02-10", "2028-02-01", "2028-02-29", id="leap-year"),
    ],
)
def test_period_range(period: str, day: str, first: str, last: str) -> None:
    result = period_range(Period(period), date.fromisoformat(day))
    assert result == (date.fromisoformat(first), date.fromisoformat(last))


# --- The amounts, checked against numbers worked out by hand ------------------


def test_adds_up_by_category_and_by_method(
    client: TestClient, engine: Engine, tara: int
) -> None:
    pay(engine, tara, 1000, "SG", "paynow", "2026-10-05 09:00")
    pay(engine, tara, 500, "SG", "card", "2026-10-06 09:00")
    pay(engine, tara, 2500, "SG", "card", "2026-10-07 09:00", category="transport")
    pay(engine, tara, 25050, "IN", "upi", "2026-10-24 09:00")

    summary = get_summary(client, tara, period="month", date="2026-10-15")

    assert summary["period"] == "month"
    assert (summary["date_from"], summary["date_to"]) == ("2026-10-01", "2026-10-31")
    # ₹ and $ stay apart.
    assert totals(summary) == {"INR": 25050, "SGD": 4000}

    inr, sgd = summary["spending"]
    assert groups(inr, "by_category") == [("food_and_drink", 25050)]
    assert groups(inr, "by_payment_method") == [("upi", 25050)]
    # Biggest first.
    assert groups(sgd, "by_category") == [("transport", 2500), ("food_and_drink", 1500)]
    assert groups(sgd, "by_payment_method") == [("card", 3000), ("paynow", 1000)]


def test_groups_have_labels_and_formatted_amounts(
    client: TestClient, engine: Engine, tara: int
) -> None:
    pay(engine, tara, 12345678, "IN", "upi", "2026-10-24 09:00")

    (inr,) = get_summary(client, tara, date="2026-10-24")["spending"]

    amount = {"minor": 12345678, "currency": "INR", "display": "₹1,23,456.78"}
    assert inr == {
        "total": amount,
        "by_category": [
            {"key": "food_and_drink", "label": "Food & drink", "amount": amount}
        ],
        "by_payment_method": [{"key": "upi", "label": "UPI", "amount": amount}],
    }


# --- What counts as spending --------------------------------------------------


@pytest.mark.parametrize(
    ("status", "direction"),
    [
        pytest.param(Status.FAILED, Direction.DEBIT, id="failed"),
        pytest.param(Status.PENDING, Direction.DEBIT, id="pending"),
        # In the default food category, like a refund: only `direction` says
        # that this is money coming in.
        pytest.param(Status.SUCCESS, Direction.CREDIT, id="money-in"),
    ],
)
def test_only_successful_payments_out_count(
    client: TestClient, engine: Engine, tara: int, status: Status, direction: Direction
) -> None:
    day = "2026-10-24 09:00"
    pay(engine, tara, 1000, "SG", "card", day)
    pay(engine, tara, 9999, "SG", "card", day, status=status, direction=direction)

    assert totals(get_summary(client, tara, date="2026-10-24")) == {"SGD": 1000}


# --- Days are local to where the payment happened -----------------------------


@pytest.mark.parametrize(
    ("country", "method", "local_time"),
    [
        # Already November in Singapore, Tara's home.
        pytest.param("IN", "upi", "2026-10-31 22:34", id="late-in-india"),
        # Still September in UTC.
        pytest.param("SG", "card", "2026-10-01 00:00", id="first-minute"),
        pytest.param("SG", "card", "2026-10-31 23:59", id="last-minute"),
    ],
)
def test_a_payment_counts_in_its_local_month_only(
    client: TestClient,
    engine: Engine,
    tara: int,
    country: str,
    method: str,
    local_time: str,
) -> None:
    pay(engine, tara, 1000, country, method, local_time)

    currency = CONFIG.countries[country].currency
    assert totals(get_summary(client, tara, date="2026-10-15")) == {currency: 1000}
    assert totals(get_summary(client, tara, date="2026-09-15")) == {}
    assert totals(get_summary(client, tara, date="2026-11-15")) == {}


def test_without_a_date_it_uses_the_newest_transactions_local_day(
    client: TestClient, engine: Engine, tara: int
) -> None:
    pay(engine, tara, 1000, "SG", "card", "2026-08-15 09:00")
    # Still 31 Aug in UTC, but 1 Sep on the clock in India.
    pay(engine, tara, 25050, "IN", "upi", "2026-09-01 00:30")

    summary = get_summary(client, tara)

    assert (summary["date_from"], summary["date_to"]) == ("2026-09-01", "2026-09-30")
    assert totals(summary) == {"INR": 25050}


# --- The demo data: compared with the raw transactions, added up in Python ----


def raw_spending(engine: Engine, user_id: int, first: str, last: str) -> dict[str, int]:
    """The same totals, worked out without any of the summary code."""
    result: Counter[str] = Counter()
    with Session(engine) as session:
        for t in session.scalars(select(Transaction)):
            zone = ZoneInfo(CONFIG.countries[t.country].timezone)
            day = t.occurred_at.astimezone(zone).date().isoformat()
            if (
                t.user_id == user_id
                and t.direction == Direction.DEBIT
                and t.status == Status.SUCCESS
                and first <= day <= last
            ):
                result[t.currency] += t.amount_minor
    return dict(result)


@pytest.mark.parametrize("name", ["Asha", "Mei", "Ravi"])
@pytest.mark.parametrize("period", ["week", "month"])
def test_totals_match_the_users_raw_transactions(
    client: TestClient, engine: Engine, name: str, period: str
) -> None:
    users = client.get("/api/users").json()
    user_id = next(u["id"] for u in users if u["name"] == name)

    summary = get_summary(client, user_id, period=period, date="2026-10-25")

    expected = raw_spending(engine, user_id, summary["date_from"], summary["date_to"])
    assert expected  # not empty, or this test would prove nothing
    assert totals(summary) == expected
    # The PRD rule: the groups add up to the total exactly.
    for spending in summary["spending"]:
        total = spending["total"]["minor"]
        assert sum(minor for _, minor in groups(spending, "by_category")) == total
        assert sum(minor for _, minor in groups(spending, "by_payment_method")) == total


# --- Nothing to show, and bad requests ----------------------------------------


def test_a_user_without_spending_gets_an_empty_summary(
    client: TestClient, tara: int
) -> None:
    # Everyone else has payments in October, so this also checks privacy.
    assert get_summary(client, tara, date="2026-10-15")["spending"] == []
    assert get_summary(client, tara)["spending"] == []


def test_unknown_user_is_404(client: TestClient) -> None:
    response = client.get("/api/users/999/summary")

    assert response.status_code == 404
    assert response.json() == {"detail": "User 999 not found"}


@pytest.mark.parametrize(
    ("name", "value"),
    [("period", "year"), ("date", "yesterday"), ("date", "9999-12-31"), ("day", "1")],
)
def test_bad_parameter_is_422_and_names_it(
    client: TestClient, tara: int, name: str, value: str
) -> None:
    response = client.get(f"/api/users/{tara}/summary", params={name: value})

    assert response.status_code == 422
    assert name in response.json()["detail"][0]["loc"]

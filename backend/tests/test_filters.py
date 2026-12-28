"""FR-02: filtering transactions, and the options for the dropdowns."""

from collections.abc import Callable
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from payment_monitor.countries import load_countries
from payment_monitor.models import Account, Direction, Status, Transaction, User

CONFIG = load_countries()

Filters = dict[str, str | list[str]]


def user_id(client: TestClient, name: str) -> int:
    users = client.get("/api/users").json()
    return next(u["id"] for u in users if u["name"] == name)


def get_filtered(client: TestClient, name: str, filters: Filters) -> list[Any]:
    params: Filters = {"limit": "100", **filters}
    url = f"/api/users/{user_id(client, name)}/transactions"
    response = client.get(url, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def add_ravi_payment(
    engine: Engine, merchant: str, country: str, local_time: str
) -> None:
    """Add one payment at an exact local time, e.g. "2026-10-24 22:34"."""
    zone = ZoneInfo(CONFIG.countries[country].timezone)
    with Session(engine) as session:
        account = session.scalars(
            select(Account)
            .join(User, Account.user_id == User.id)
            .where(User.name == "Ravi", Account.country == country)
            .order_by(Account.id)
        ).first()
        assert account is not None
        session.add(
            Transaction(
                user_id=account.user_id,
                account_id=account.id,
                amount_minor=1000,
                currency=account.currency,
                direction=Direction.DEBIT,
                merchant_name=merchant,
                category="food_and_drink",
                status=Status.SUCCESS,
                occurred_at=datetime.fromisoformat(local_time).replace(tzinfo=zone),
                country=country,
                city="Test city",
                lat=0.0,
                lng=0.0,
            )
        )
        session.commit()


def local_day(t: Any) -> str:
    """The date shown on screen for this row, e.g. "2026-10-24"."""
    zone = ZoneInfo(t["location"]["time_zone"])
    return datetime.fromisoformat(t["occurred_at"]).astimezone(zone).date().isoformat()


# Where each filter's value is found in the JSON.
FIELDS: dict[str, Callable[[Any], str]] = {
    "country": lambda t: t["location"]["country"],
    "currency": lambda t: t["amount"]["currency"],
    "payment_method": lambda t: t["payment_method"]["key"],
    "category": lambda t: t["category"],
    "status": lambda t: t["status"],
}


# --- One filter at a time -----------------------------------------------------


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("country", "IN"),
        ("currency", "INR"),
        ("payment_method", "upi"),
        ("category", "groceries"),
        ("status", "failed"),
    ],
)
def test_each_filter_returns_only_matching_rows(
    client: TestClient, name: str, value: str
) -> None:
    transactions = get_filtered(client, "Ravi", {name: value})

    # Also fails if nothing came back: an empty set isn't {value}.
    assert {FIELDS[name](t) for t in transactions} == {value}


def test_a_filter_leaves_out_no_matching_rows(client: TestClient) -> None:
    # Ravi's India rows, split by payment method, must add up to all of them.
    everything = get_filtered(client, "Ravi", {"country": "IN"})
    parts = [
        get_filtered(client, "Ravi", {"country": "IN", "payment_method": method})
        for method in CONFIG.countries["IN"].payment_methods
    ]

    assert 0 < len(everything) < 100  # not cut off by the limit
    assert sum(len(part) for part in parts) == len(everything)


# --- Combining filters --------------------------------------------------------


def test_different_filters_narrow_the_result(client: TestClient) -> None:
    transactions = get_filtered(
        client, "Ravi", {"country": "IN", "category": "transport"}
    )

    seen = {(t["location"]["country"], t["category"]) for t in transactions}
    assert seen == {("IN", "transport")}


def test_several_values_in_one_filter_widen_it(client: TestClient) -> None:
    transactions = get_filtered(client, "Ravi", {"status": ["failed", "pending"]})

    assert {t["status"] for t in transactions} == {"failed", "pending"}


def test_a_valid_combination_without_matches_is_empty(client: TestClient) -> None:
    filters: Filters = {"country": "IN", "payment_method": "paynow"}
    assert get_filtered(client, "Ravi", filters) == []


# --- Dates: the local day, where the payment happened -------------------------


@pytest.mark.parametrize(
    ("country", "local_time"),
    [
        # Already 25 Oct in Singapore, where Ravi lives.
        pytest.param("IN", "2026-10-24 22:34", id="late-dinner-in-india"),
        # Still 23 Oct in UTC.
        pytest.param("IN", "2026-10-24 00:00", id="first-minute-in-india"),
        pytest.param("SG", "2026-10-24 00:00", id="first-minute-in-singapore"),
        pytest.param("SG", "2026-10-24 23:59", id="last-minute-in-singapore"),
    ],
)
def test_a_payment_is_found_on_its_local_day_only(
    client: TestClient, engine: Engine, country: str, local_time: str
) -> None:
    add_ravi_payment(engine, "Test payment", country, local_time)

    days_found = [
        day
        for day in ("2026-10-23", "2026-10-24", "2026-10-25")
        for t in get_filtered(client, "Ravi", {"date_from": day, "date_to": day})
        if t["merchant_name"] == "Test payment"
    ]
    assert days_found == ["2026-10-24"]


def test_a_range_includes_its_first_and_last_day(
    client: TestClient, engine: Engine
) -> None:
    add_ravi_payment(engine, "Too early", "IN", "2026-10-21 23:59")
    add_ravi_payment(engine, "First minute", "IN", "2026-10-22 00:00")
    add_ravi_payment(engine, "Last minute", "SG", "2026-10-31 23:59")
    add_ravi_payment(engine, "Too late", "SG", "2026-11-01 00:00")

    transactions = get_filtered(
        client, "Ravi", {"date_from": "2026-10-22", "date_to": "2026-10-31"}
    )
    merchants = {t["merchant_name"] for t in transactions}

    assert {"First minute", "Last minute"} <= merchants
    assert merchants.isdisjoint({"Too early", "Too late"})


def test_a_range_can_be_open_at_one_end(client: TestClient) -> None:
    newest = get_filtered(client, "Ravi", {"date_from": "2026-11-20"})
    oldest = get_filtered(client, "Ravi", {"date_to": "2026-09-10"})

    assert newest and all(local_day(t) >= "2026-11-20" for t in newest)
    assert oldest and all(local_day(t) <= "2026-09-10" for t in oldest)


# --- Bad values are a 422, not an empty list ----------------------------------


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("country", "XX"),
        ("country", "in"),
        ("currency", "USD"),
        ("payment_method", "venmo"),
        ("category", "fod"),
        ("status", "faild"),
        ("statuss", "failed"),
        ("date_from", "yesterday"),
        ("date_from", "0001-01-01"),
        ("date_to", "9999-12-31"),
    ],
)
def test_bad_filter_is_422_and_names_the_filter(
    client: TestClient, name: str, value: str
) -> None:
    url = f"/api/users/{user_id(client, 'Ravi')}/transactions"
    response = client.get(url, params={name: value})

    assert response.status_code == 422
    assert name in response.json()["detail"][0]["loc"]


def test_dates_in_the_wrong_order_are_422(client: TestClient) -> None:
    url = f"/api/users/{user_id(client, 'Ravi')}/transactions"
    response = client.get(
        url, params={"date_from": "2026-10-31", "date_to": "2026-10-22"}
    )

    assert response.status_code == 422
    assert "date_from must not be after date_to" in response.text


# --- Privacy: filters never open the door to other users' rows ----------------


@pytest.mark.parametrize("name", ["Asha", "Mei", "Ravi"])
@pytest.mark.parametrize(
    "filters",
    [
        pytest.param({"country": ["IN", "SG"]}, id="every-country"),
        pytest.param({"status": ["success", "pending", "failed"]}, id="every-status"),
        # The date filter contains an OR, the easiest place to make this mistake.
        pytest.param({"date_from": "2026-10-22", "date_to": "2026-10-31"}, id="dates"),
    ],
)
def test_filters_only_return_the_users_own_rows(
    client: TestClient, name: str, filters: Filters
) -> None:
    transactions = get_filtered(client, name, filters)

    assert {t["user_id"] for t in transactions} == {user_id(client, name)}


# --- GET /api/options ---------------------------------------------------------


def test_options_come_from_the_config(client: TestClient) -> None:
    options = client.get("/api/options").json()

    assert options["countries"] == [
        {"key": "IN", "label": "India"},
        {"key": "SG", "label": "Singapore"},
    ]
    assert options["currencies"] == [
        {"key": "INR", "label": "INR"},
        {"key": "SGD", "label": "SGD"},
    ]
    assert {"key": "apple_pay", "label": "Apple Pay"} in options["payment_methods"]
    assert {"key": "food_and_drink", "label": "Food & drink"} in options["categories"]


def test_every_option_is_accepted_as_a_filter(client: TestClient) -> None:
    # The dropdowns and the filters must never disagree.
    filter_names = {
        "countries": "country",
        "currencies": "currency",
        "payment_methods": "payment_method",
        "categories": "category",
    }
    options = client.get("/api/options").json()

    assert set(options) == set(filter_names)
    for group, name in filter_names.items():
        assert options[group]
        for option in options[group]:
            get_filtered(client, "Ravi", {name: option["key"]})  # checks for 200

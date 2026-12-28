from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from payment_monitor.api import get_session
from payment_monitor.countries import load_countries
from payment_monitor.main import create_app
from payment_monitor.models import Transaction, User
from payment_monitor.money import Money
from payment_monitor.seed import seed_database

CONFIG = load_countries()


@pytest.fixture
def client(engine: Engine) -> Iterator[TestClient]:
    """The real app, but every request uses the test's temporary database."""
    with Session(engine) as session:
        seed_database(session, CONFIG, seed=42)
        session.commit()

    def session_on_test_db() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = session_on_test_db  # the one-line swap
    with TestClient(app) as test_client:
        yield test_client


def user_id(engine: Engine, name: str) -> int:
    with Session(engine) as session:
        return session.scalars(select(User.id).where(User.name == name)).one()


def get_transactions(client: TestClient, uid: int, limit: int = 100) -> list[Any]:
    response = client.get(f"/api/users/{uid}/transactions", params={"limit": limit})
    assert response.status_code == 200
    return response.json()


# --- GET /api/users --------------------------------------------------------------


def test_lists_the_demo_users(client: TestClient) -> None:
    response = client.get("/api/users")

    assert response.status_code == 200
    users = response.json()
    assert [u["name"] for u in users] == ["Asha", "Mei", "Ravi"]
    assert set(users[0]) == {"id", "name", "home_country", "home_currency"}


# --- GET /api/users/{id}/transactions: the happy path ------------------------------


def test_returns_10_newest_first_by_default(client: TestClient, engine: Engine) -> None:
    response = client.get(f"/api/users/{user_id(engine, 'Asha')}/transactions")

    assert response.status_code == 200
    times = [t["occurred_at"] for t in response.json()]
    assert len(times) == 10
    assert times == sorted(times, reverse=True)


def test_limit_changes_how_many(client: TestClient, engine: Engine) -> None:
    uid = user_id(engine, "Mei")
    assert len(get_transactions(client, uid, limit=3)) == 3
    assert len(get_transactions(client, uid, limit=100)) == 100


def test_json_shape_matches_the_contract(client: TestClient, engine: Engine) -> None:
    transaction = get_transactions(client, user_id(engine, "Asha"), limit=1)[0]

    assert set(transaction) == {
        "id",
        "user_id",
        "amount",
        "direction",
        "merchant_name",
        "category",
        "payment_method",
        "status",
        "occurred_at",
        "location",
    }
    assert set(transaction["amount"]) == {"minor", "currency", "display"}
    assert set(transaction["payment_method"]) == {"key", "label"}
    assert set(transaction["location"]) == {"country", "city", "time_zone"}
    assert transaction["occurred_at"].endswith("Z")  # UTC


def test_ravi_sees_inr_and_sgd_amounts(client: TestClient, engine: Engine) -> None:
    # The M2 exit gate, checked at the API level.
    transactions = get_transactions(client, user_id(engine, "Ravi"))

    assert {t["amount"]["currency"] for t in transactions} == {"INR", "SGD"}
    for t in transactions:
        locale = CONFIG.countries[t["location"]["country"]].locale
        expected = Money(t["amount"]["minor"], t["amount"]["currency"]).format(locale)
        assert t["amount"]["display"] == expected


def test_payment_methods_have_labels(client: TestClient, engine: Engine) -> None:
    transactions = get_transactions(client, user_id(engine, "Mei"))

    methods = [t["payment_method"] for t in transactions]
    assert {m["key"]: m["label"] for m in methods} == {
        "apple_pay": "Apple Pay",
        "card": "Card",
        "paynow": "PayNow",
    }


def test_time_zone_follows_the_country(client: TestClient, engine: Engine) -> None:
    # Ravi lives in Singapore and visited India, so he has rows in both zones.
    transactions = get_transactions(client, user_id(engine, "Ravi"))

    locations = [t["location"] for t in transactions]
    assert {(loc["country"], loc["time_zone"]) for loc in locations} == {
        ("IN", "Asia/Kolkata"),
        ("SG", "Asia/Singapore"),
    }


# --- Bad requests --------------------------------------------------------------------


def test_unknown_user_is_404(client: TestClient) -> None:
    response = client.get("/api/users/999/transactions")

    assert response.status_code == 404
    assert response.json() == {"detail": "User 999 not found"}


@pytest.mark.parametrize("limit", ["0", "101", "-5", "abc"])
def test_invalid_limit_is_422(client: TestClient, engine: Engine, limit: str) -> None:
    uid = user_id(engine, "Asha")
    response = client.get(f"/api/users/{uid}/transactions", params={"limit": limit})
    assert response.status_code == 422


# --- Privacy (PRD: "each user sees only their own transactions") --------------------


@pytest.mark.parametrize("name", ["Asha", "Mei", "Ravi"])
def test_a_user_only_ever_gets_their_own_transactions(
    client: TestClient, engine: Engine, name: str
) -> None:
    uid = user_id(engine, name)
    from_api = get_transactions(client, uid)

    with Session(engine) as session:
        theirs = set(
            session.scalars(select(Transaction.id).where(Transaction.user_id == uid))
        )

    assert from_api  # not empty, or this test would prove nothing
    assert all(t["user_id"] == uid for t in from_api)
    assert {t["id"] for t in from_api} <= theirs

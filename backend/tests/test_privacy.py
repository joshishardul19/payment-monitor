"""FR-05: each user sees only their own transactions, on every endpoint.

The endpoints come from the app itself, so a new one is checked as soon as it
exists. Nobody has to remember to add it here.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import ColumnElement, Engine, delete
from sqlalchemy.orm import Session

from payment_monitor.main import app
from payment_monitor.models import Transaction

PATHS: dict[str, dict[str, Any]] = app.openapi()["paths"]
USER_PATHS = sorted(path for path in PATHS if "{user_id}" in path)

# These never show transactions. Think twice before adding one here.
PUBLIC_PATHS = {"/", "/health", "/api/users", "/api/options"}


def get(client: TestClient, url: str) -> Any:
    response = client.get(url)
    assert response.status_code == 200, response.text
    return response.json()


def delete_transactions(engine: Engine, condition: ColumnElement[bool]) -> None:
    with Session(engine) as session:
        session.execute(delete(Transaction).where(condition))
        session.commit()


@pytest.mark.parametrize("name", ["Asha", "Mei", "Ravi"])
@pytest.mark.parametrize("path", USER_PATHS)
def test_only_the_users_own_data_affects_the_answer(
    client: TestClient, engine: Engine, path: str, name: str
) -> None:
    users = get(client, "/api/users")
    user_id = next(u["id"] for u in users if u["name"] == name)
    url = path.format(user_id=user_id)
    before = get(client, url)

    # Everyone else's transactions disappear: the answer must not notice.
    delete_transactions(engine, Transaction.user_id != user_id)
    assert get(client, url) == before

    # The user's own disappear: now it must change. Otherwise an endpoint that
    # always answers the same would pass the check above.
    delete_transactions(engine, Transaction.user_id == user_id)
    assert get(client, url) != before


def test_every_endpoint_is_either_public_or_checked_above() -> None:
    assert USER_PATHS  # not empty, or the test above would check nothing
    assert set(PATHS) == PUBLIC_PATHS | set(USER_PATHS), (
        "New endpoint: put {user_id} in its path, or add it to PUBLIC_PATHS if "
        "it never shows transactions."
    )


@pytest.mark.parametrize("path", USER_PATHS)
def test_user_endpoints_only_read(path: str) -> None:
    # The test above only sends GET requests. An endpoint that changes data
    # needs its own privacy test; add it before you allow the method here.
    assert set(PATHS[path]) == {"get"}

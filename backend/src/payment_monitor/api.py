"""The /api endpoints."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from payment_monitor.countries import CountryConfig
from payment_monitor.models import Account, Transaction, User
from payment_monitor.money import Money
from payment_monitor.schemas import AmountOut, LocationOut, TransactionOut, UserOut

router = APIRouter(prefix="/api", tags=["users"])


# --- Dependencies: things an endpoint asks for, which FastAPI provides --------


def get_session(request: Request) -> Iterator[Session]:
    """One database session per request, closed when the request ends.

    Tests replace this with a session on a temporary database
    (app.dependency_overrides).
    """
    with Session(request.app.state.engine) as session:
        yield session


def get_countries(request: Request) -> CountryConfig:
    return request.app.state.countries


SessionDep = Annotated[Session, Depends(get_session)]
CountriesDep = Annotated[CountryConfig, Depends(get_countries)]


# --- Endpoints -------------------------------------------------------------------


@router.get("/users")
def list_users(session: SessionDep) -> list[UserOut]:
    """All demo users (for the user switcher, FR-05)."""
    users = session.scalars(select(User).order_by(User.id))
    return [UserOut.model_validate(user, from_attributes=True) for user in users]


@router.get(
    "/users/{user_id}/transactions",
    responses={404: {"description": "No user with this id"}},
)
def list_transactions(
    user_id: int,
    session: SessionDep,
    countries: CountriesDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[TransactionOut]:
    """One user's transactions, newest first. Never another user's (privacy)."""
    if session.get(User, user_id) is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    query = (
        select(Transaction, Account.payment_method)
        .join(Account, Transaction.account_id == Account.id)
        .where(Transaction.user_id == user_id)
        # id breaks ties, so two payments in the same minute keep a fixed order
        .order_by(Transaction.occurred_at.desc(), Transaction.id.desc())
        .limit(limit)
    )
    return [
        to_transaction_out(transaction, payment_method, countries)
        for transaction, payment_method in session.execute(query)
    ]


def to_transaction_out(
    t: Transaction, payment_method: str, countries: CountryConfig
) -> TransactionOut:
    money = Money(t.amount_minor, t.currency)
    locale = countries.countries[t.country].locale
    return TransactionOut(
        id=t.id,
        user_id=t.user_id,
        amount=AmountOut(
            minor=money.amount_minor,
            currency=money.currency,
            display=money.format(locale),
        ),
        direction=t.direction,
        merchant_name=t.merchant_name,
        category=t.category,
        payment_method=payment_method,
        status=t.status,
        occurred_at=t.occurred_at,
        location=LocationOut(country=t.country, city=t.city),
    )

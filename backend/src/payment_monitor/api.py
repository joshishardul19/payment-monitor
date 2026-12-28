"""The /api endpoints."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from payment_monitor.countries import CountryConfig
from payment_monitor.filters import (
    TransactionFilters,
    check_known_values,
    filter_conditions,
)
from payment_monitor.models import Account, Transaction, User
from payment_monitor.money import Money
from payment_monitor.schemas import (
    AmountOut,
    LocationOut,
    OptionOut,
    OptionsOut,
    PaymentMethodOut,
    SummaryOut,
    TransactionOut,
    UserOut,
)
from payment_monitor.summary import SummaryQuery, summarise_spending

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


@router.get("/options")
def list_options(countries: CountriesDep) -> OptionsOut:
    """The choices for the filter dropdowns (FR-02). The same for every user."""
    return OptionsOut(
        countries=[
            OptionOut(key=code, label=country.label)
            for code, country in countries.countries.items()
        ],
        currencies=[
            OptionOut(key=currency, label=currency) for currency in countries.currencies
        ],
        payment_methods=[
            OptionOut(key=key, label=method.label)
            for key, method in countries.payment_methods.items()
        ],
        categories=[
            OptionOut(key=key, label=category.label)
            for key, category in countries.categories.items()
        ],
    )


@router.get(
    "/users/{user_id}/transactions",
    responses={404: {"description": "No user with this id"}},
)
def list_transactions(
    user_id: int,
    session: SessionDep,
    countries: CountriesDep,
    filters: Annotated[TransactionFilters, Query()],
) -> list[TransactionOut]:
    """One user's transactions, newest first. Never another user's (privacy).

    Different filters narrow the result. Repeat a filter to widen it:
    `?status=failed&status=pending`. Dates are local to each transaction's country.
    """
    check_known_values(filters, countries)
    check_user_exists(session, user_id)

    query = (
        select(Transaction, Account.payment_method)
        .join(Account, Transaction.account_id == Account.id)
        .where(Transaction.user_id == user_id)
        .where(*filter_conditions(filters, countries))
        # id breaks ties, so two payments in the same minute keep a fixed order
        .order_by(Transaction.occurred_at.desc(), Transaction.id.desc())
        .limit(filters.limit)
    )
    return [
        to_transaction_out(transaction, method_key, countries)
        for transaction, method_key in session.execute(query)
    ]


@router.get(
    "/users/{user_id}/summary",
    responses={404: {"description": "No user with this id"}},
)
def get_summary(
    user_id: int,
    session: SessionDep,
    countries: CountriesDep,
    query: Annotated[SummaryQuery, Query()],
) -> SummaryOut:
    """One user's spending in a day, week or month (FR-04).

    Only successful payments going out count. `date` is any day in the period;
    without it, the period of the user's newest transaction is used.
    """
    check_user_exists(session, user_id)
    return summarise_spending(session, user_id, query, countries)


# --- Helpers ---------------------------------------------------------------------


def check_user_exists(session: Session, user_id: int) -> None:
    if session.get(User, user_id) is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")


def to_transaction_out(
    t: Transaction, method_key: str, countries: CountryConfig
) -> TransactionOut:
    # A country or method missing from the config raises KeyError (a 500) on
    # purpose: the config and the data disagree, and that needs fixing.
    country = countries.countries[t.country]
    method = countries.payment_methods[method_key]
    money = Money(t.amount_minor, t.currency)
    return TransactionOut(
        id=t.id,
        user_id=t.user_id,
        amount=AmountOut.from_money(money, country.locale),
        direction=t.direction,
        merchant_name=t.merchant_name,
        category=t.category,
        payment_method=PaymentMethodOut(key=method_key, label=method.label),
        status=t.status,
        occurred_at=t.occurred_at,
        location=LocationOut(
            country=t.country, city=t.city, time_zone=country.timezone
        ),
    )

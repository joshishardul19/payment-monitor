"""Spending summaries (FR-04): how much a user spent in a day, week or month.

What counts as spending: successful payments going out. Failed and pending ones
are left out (the money hasn't left, or not for sure), and so is money coming in.
"""

from calendar import monthrange
from collections import defaultdict
from collections.abc import Mapping
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from payment_monitor.countries import CountryConfig
from payment_monitor.filters import FilterDate, in_local_days
from payment_monitor.models import Account, Direction, Status, Transaction
from payment_monitor.money import Money
from payment_monitor.schemas import (
    AmountOut,
    CurrencySpendingOut,
    Period,
    SpendingGroupOut,
    SummaryOut,
)


class SummaryQuery(BaseModel):
    """The query parameters. `date` is any day inside the period you want."""

    model_config = ConfigDict(extra="forbid")

    period: Period = Period.MONTH
    date: FilterDate | None = None  # None: the day of the newest transaction


def summarise_spending(
    session: Session, user_id: int, query: SummaryQuery, config: CountryConfig
) -> SummaryOut:
    day = query.date or newest_local_day(session, user_id, config)
    first, last = period_range(query.period, day)

    # The database adds up each (currency, category, method) combination, so
    # Python gets a handful of rows, not every transaction.
    rows = session.execute(
        select(
            Transaction.currency,
            Transaction.category,
            Account.payment_method,
            func.sum(Transaction.amount_minor),
        )
        .join(Account, Transaction.account_id == Account.id)
        .where(Transaction.user_id == user_id)
        .where(Transaction.direction == Direction.DEBIT)
        .where(Transaction.status == Status.SUCCESS)
        .where(in_local_days(first, last, config))
        .group_by(Transaction.currency, Transaction.category, Account.payment_method)
    )

    by_category: defaultdict[str, list[tuple[str, Money]]] = defaultdict(list)
    by_method: defaultdict[str, list[tuple[str, Money]]] = defaultdict(list)
    for currency, category, method, amount_minor in rows:
        money = Money(amount_minor, currency)
        by_category[currency].append((category, money))
        by_method[currency].append((method, money))

    category_labels = {key: c.label for key, c in config.categories.items()}
    method_labels = {key: m.label for key, m in config.payment_methods.items()}

    # One block per currency: ₹ and $ can't be added until M4 converts them.
    spending: list[CurrencySpendingOut] = []
    for currency in sorted(by_category):
        locale = config.locale_for_currency(currency)
        total = add_up([money for _, money in by_category[currency]])
        spending.append(
            CurrencySpendingOut(
                total=AmountOut.from_money(total, locale),
                by_category=to_groups(by_category[currency], category_labels, locale),
                by_payment_method=to_groups(by_method[currency], method_labels, locale),
            )
        )

    return SummaryOut(
        period=query.period, date_from=first, date_to=last, spending=spending
    )


def period_range(period: Period, day: date) -> tuple[date, date]:
    """The first and last day of the period that contains `day`."""
    match period:
        case Period.DAY:
            return day, day
        case Period.WEEK:
            monday = day - timedelta(days=day.weekday())  # Monday is 0
            return monday, monday + timedelta(days=6)
        case Period.MONTH:
            _, days_in_month = monthrange(day.year, day.month)
            return day.replace(day=1), day.replace(day=days_in_month)


def newest_local_day(session: Session, user_id: int, config: CountryConfig) -> date:
    """The local day of the user's newest transaction.

    Not the real today: the demo data ends on a fixed date, so a summary of
    "this month" would be empty.
    """
    newest = session.scalars(
        select(Transaction)
        .where(Transaction.user_id == user_id)
        .order_by(Transaction.occurred_at.desc(), Transaction.id.desc())
        .limit(1)
    ).first()
    if newest is None:
        return datetime.now(UTC).date()  # nothing to sum up, so any day will do
    zone = ZoneInfo(config.countries[newest.country].timezone)
    return newest.occurred_at.astimezone(zone).date()


def add_up(amounts: list[Money]) -> Money:
    """Add up at least one amount. Money refuses to mix currencies."""
    total = Money(0, amounts[0].currency)
    for amount in amounts:
        total += amount
    return total


def to_groups(
    parts: list[tuple[str, Money]], labels: Mapping[str, str], locale: str
) -> list[SpendingGroupOut]:
    """Add up the parts that share a key, biggest total first."""
    grouped: defaultdict[str, list[Money]] = defaultdict(list)
    for key, money in parts:
        grouped[key].append(money)

    totals = [(key, add_up(amounts)) for key, amounts in grouped.items()]
    # The key breaks ties, so equal totals keep a fixed order.
    totals.sort(key=lambda item: (-item[1].amount_minor, item[0]))
    return [
        # A key missing from the config is a KeyError (a 500) on purpose.
        SpendingGroupOut(
            key=key, label=labels[key], amount=AmountOut.from_money(total, locale)
        )
        for key, total in totals
    ]

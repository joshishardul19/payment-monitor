"""The transaction filters (FR-02): what a request may ask for, and the SQL for it.

Different filters narrow the result:       failed AND paid by UPI
Several values in one filter widen it:     failed OR pending
    ?status=failed&status=pending&payment_method=upi
"""

from collections.abc import Collection
from datetime import date, datetime, time, timedelta
from typing import Annotated, Self
from zoneinfo import ZoneInfo

from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import ColumnElement, and_, or_

from payment_monitor.countries import CountryConfig
from payment_monitor.models import Account, Status, Transaction

# Python can't go past the year 9999, so adding a day to 9999-12-31 would crash.
# Sensible limits turn that into a clear 422 instead.
FilterDate = Annotated[date, Field(ge=date(2000, 1, 1), le=date(2099, 12, 31))]


class TransactionFilters(BaseModel):
    """The query parameters. An empty list or None means "don't filter"."""

    # A misspelt name (?statuss=failed) is an error, not silently ignored.
    model_config = ConfigDict(extra="forbid")

    country: list[str] = []
    currency: list[str] = []
    payment_method: list[str] = []
    category: list[str] = []
    status: list[Status] = []
    date_from: FilterDate | None = None  # both days are included
    date_to: FilterDate | None = None
    limit: int = Field(default=10, ge=1, le=100)

    @model_validator(mode="after")
    def check_date_order(self) -> Self:
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("date_from must not be after date_to")
        return self


def check_known_values(filters: TransactionFilters, config: CountryConfig) -> None:
    """Reject values that aren't in countries.yaml, with a 422.

    An empty list would be misleading: ?category=fod would look like "you spent
    nothing on food". Pydantic can't check these, because the allowed values
    come from the config file, not from code.
    """
    checks: list[tuple[str, list[str], Collection[str]]] = [
        ("country", filters.country, config.countries),
        ("currency", filters.currency, config.currencies),
        ("payment_method", filters.payment_method, config.payment_methods),
        ("category", filters.category, config.categories),
    ]
    errors = [
        # The same shape as FastAPI's own 422 errors.
        {
            "type": "unknown_value",
            "loc": ("query", name),
            "msg": f"Unknown {name} {value!r}. Allowed: {', '.join(allowed)}",
            "input": value,
        }
        for name, values, allowed in checks
        for value in values
        if value not in allowed
    ]
    if errors:
        raise RequestValidationError(errors)


def filter_conditions(
    filters: TransactionFilters, config: CountryConfig
) -> list[ColumnElement[bool]]:
    """The filters as SQL conditions. A row must match all of them.

    The query must join Account, because the payment method is stored there.
    This never limits the rows to one user: the endpoint has to do that itself.
    """
    conditions: list[ColumnElement[bool]] = []
    if filters.country:
        conditions.append(Transaction.country.in_(filters.country))
    if filters.currency:
        conditions.append(Transaction.currency.in_(filters.currency))
    if filters.payment_method:
        conditions.append(Account.payment_method.in_(filters.payment_method))
    if filters.category:
        conditions.append(Transaction.category.in_(filters.category))
    if filters.status:
        conditions.append(Transaction.status.in_(filters.status))
    if filters.date_from or filters.date_to:
        conditions.append(in_local_days(filters.date_from, filters.date_to, config))
    return conditions


def in_local_days(
    first: date | None, last: date | None, config: CountryConfig
) -> ColumnElement[bool]:
    """Transactions from `first` to `last`, on the calendar of their own country.

    24 Oct starts at 18:30 UTC (23 Oct) in India, but at 16:00 UTC in Singapore.
    So each country gets its own start and end:
        (country is IN and time is in IN's range) or (country is SG and ...)
    """
    per_country: list[ColumnElement[bool]] = []
    for code, country in config.countries.items():
        zone = ZoneInfo(country.timezone)
        parts: list[ColumnElement[bool]] = [Transaction.country == code]
        if first:
            parts.append(Transaction.occurred_at >= start_of_day(first, zone))
        if last:
            # "Before the next day starts" includes all of the last day, even
            # 23:59:59.999.
            next_day = last + timedelta(days=1)
            parts.append(Transaction.occurred_at < start_of_day(next_day, zone))
        per_country.append(and_(*parts))
    return or_(*per_country)


def start_of_day(day: date, zone: ZoneInfo) -> datetime:
    """Midnight in that time zone. The UTCDateTime column converts it to UTC."""
    return datetime.combine(day, time.min, tzinfo=zone)

"""The API's JSON shapes: the contract with the frontend.

Only the fields listed here are ever sent. The frontend's types are generated
from them: after a change, run ./scripts/generate-api.sh from the repo root.
"""

from datetime import date, datetime
from enum import StrEnum
from typing import Self

from pydantic import BaseModel

from payment_monitor.models import Direction, Status
from payment_monitor.money import Money


class UserOut(BaseModel):
    id: int
    name: str
    home_country: str
    home_currency: str


class AmountOut(BaseModel):
    minor: int  # 25050, for sorting and totals
    currency: str  # "INR"
    display: str  # "₹250.50", formatted for the transaction's country

    @classmethod
    def from_money(cls, money: Money, locale: str) -> Self:
        return cls(
            minor=money.amount_minor,
            currency=money.currency,
            display=money.format(locale),
        )


class PaymentMethodOut(BaseModel):
    key: str  # "apple_pay", for filtering
    label: str  # "Apple Pay", for showing


class LocationOut(BaseModel):
    country: str
    city: str
    time_zone: str  # "Asia/Kolkata", to show occurred_at in local time


class TransactionOut(BaseModel):
    id: int
    user_id: int
    amount: AmountOut
    direction: Direction
    merchant_name: str
    category: str
    payment_method: PaymentMethodOut
    status: Status
    occurred_at: datetime  # UTC, sent as "2026-10-25T03:15:00Z"
    location: LocationOut


class OptionOut(BaseModel):
    """One choice in a dropdown."""

    key: str  # "apple_pay", to send back as a filter
    label: str  # "Apple Pay", for showing


class OptionsOut(BaseModel):
    # No statuses: they're fixed in code, so the frontend already has them in
    # its generated types.
    countries: list[OptionOut]
    currencies: list[OptionOut]
    payment_methods: list[OptionOut]
    categories: list[OptionOut]


class Period(StrEnum):
    DAY = "day"
    WEEK = "week"  # Monday to Sunday
    MONTH = "month"  # a calendar month


class SpendingGroupOut(BaseModel):
    """One line of a summary, e.g. everything spent on transport."""

    key: str  # "food_and_drink" or "upi"
    label: str  # "Food & drink" or "UPI"
    amount: AmountOut


class CurrencySpendingOut(BaseModel):
    """Spending in one currency. Both lists add up to `total` exactly."""

    total: AmountOut
    by_category: list[SpendingGroupOut]  # biggest first
    by_payment_method: list[SpendingGroupOut]


class SummaryOut(BaseModel):
    period: Period
    date_from: date  # both days are included
    date_to: date
    spending: list[CurrencySpendingOut]  # one per currency; empty if none

"""The API's JSON shapes: the contract with the frontend.

Only the fields listed here are ever sent. The frontend's types are generated
from them: after a change, run ./scripts/generate-api.sh from the repo root.
"""

from datetime import datetime

from pydantic import BaseModel

from payment_monitor.models import Direction, Status


class UserOut(BaseModel):
    id: int
    name: str
    home_country: str
    home_currency: str


class AmountOut(BaseModel):
    minor: int  # 25050, for sorting and totals
    currency: str  # "INR"
    display: str  # "₹250.50", formatted for the transaction's country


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

"""The API's JSON shapes: the contract with the frontend.

Only the fields listed here are ever sent. Change one and the frontend's types
(Step 6) must change too, so tests check these shapes exactly.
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


class LocationOut(BaseModel):
    country: str
    city: str


class TransactionOut(BaseModel):
    id: int
    user_id: int
    amount: AmountOut
    direction: Direction
    merchant_name: str
    category: str
    payment_method: str
    status: Status
    occurred_at: datetime  # UTC, sent as "2026-10-25T03:15:00Z"
    location: LocationOut

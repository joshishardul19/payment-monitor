"""Database tables (SQLAlchemy 2), from the data model in docs/PRD.md.

The database itself enforces these rules, as a last line of defence:
- amounts are positive whole numbers of minor units (ADR-0004)
- direction and status only take their allowed values
- every row points to a user and account that exist (foreign keys)
- times are timezone-aware and stored in UTC

Rules that depend on config (valid currencies, payment methods per country)
are checked in Python, because they change when countries.yaml changes.
"""

from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
    TypeDecorator,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    # Predictable names for constraints and indexes, so future migrations can
    # find and change them (SQLite needs names to alter anything).
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


# --- Column types --------------------------------------------------------------


class UTCDateTime(TypeDecorator[datetime]):
    """A datetime column that is always in UTC.

    It refuses times without a time zone (they're ambiguous), converts the rest
    to UTC before saving, and gives them back with tzinfo=UTC. SQLite has no
    time zones of its own, so this keeps the PRD rule "times in UTC".
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("datetime has no time zone; use e.g. tzinfo=UTC")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        return None if value is None else value.replace(tzinfo=UTC)


class Direction(StrEnum):
    DEBIT = "debit"  # money out: spending
    CREDIT = "credit"  # money in: salary, refunds


class Status(StrEnum):
    SUCCESS = "success"
    PENDING = "pending"
    FAILED = "failed"


def enum_values(enum_class: type[StrEnum]) -> list[str]:
    return [member.value for member in enum_class]


def string_enum(enum_class: type[StrEnum], name: str) -> SQLEnum:
    """Store a StrEnum as its text value ("debit"), with a CHECK constraint."""
    return SQLEnum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        values_callable=enum_values,
        length=20,
    )


# --- Tables --------------------------------------------------------------------


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    home_country: Mapped[str] = mapped_column(String(2))
    home_currency: Mapped[str] = mapped_column(String(3))


class Account(Base):
    """One payment instrument, e.g. Ravi's Visa card or his UPI ID."""

    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    country: Mapped[str] = mapped_column(String(2))
    currency: Mapped[str] = mapped_column(String(3))
    payment_method: Mapped[str] = mapped_column(String(30))
    # Masked, e.g. "Visa •• 4242". Never a full card number or UPI ID (PRD).
    display_label: Mapped[str] = mapped_column(String(50))


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount_minor > 0", name="amount_positive"),
        # The API's main query (Step 5): one user's transactions, newest first.
        Index("ix_transactions_user_id_occurred_at", "user_id", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    amount_minor: Mapped[int]  # always positive; `direction` says in or out
    currency: Mapped[str] = mapped_column(String(3))
    direction: Mapped[Direction] = mapped_column(string_enum(Direction, "direction"))
    merchant_name: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(50))
    status: Mapped[Status] = mapped_column(string_enum(Status, "status"))
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime())
    country: Mapped[str] = mapped_column(String(2))
    city: Mapped[str] = mapped_column(String(100))
    # Coordinates are measurements, not money, so floats are fine here.
    lat: Mapped[float]
    lng: Mapped[float]

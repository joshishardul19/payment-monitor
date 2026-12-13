"""Money: an amount in integer minor units plus an ISO 4217 currency (ADR-0004).

Rules:
- Amounts are whole numbers of the currency's smallest unit (paise, cents).
  Never floats.
- You can't add, subtract or compare amounts in different currencies.
- Rounding happens once, half to even, when converting from a Decimal.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal
from functools import total_ordering

from babel import Locale
from babel.numbers import format_currency, get_currency_precision, is_currency


class CurrencyMismatchError(ValueError):
    """Raised when an operation mixes two currencies, e.g. INR + SGD."""


@total_ordering
@dataclass(frozen=True)
class Money:
    amount_minor: int
    currency: str

    def __post_init__(self) -> None:
        # type() rather than isinstance(): True and False are ints in Python.
        if type(self.amount_minor) is not int:
            raise TypeError(
                f"amount_minor must be an int, got {type(self.amount_minor).__name__}"
            )
        if not is_currency(self.currency):
            raise ValueError(f"Unknown ISO 4217 currency code: {self.currency!r}")

    # --- Converting to and from Decimal -------------------------------------

    @classmethod
    def from_decimal(cls, amount: Decimal, currency: str) -> Money:
        """Decimal("250.50"), "INR" -> Money(25050, "INR"), rounding half to even."""
        precision = get_currency_precision(currency)
        minor = (amount * 10**precision).quantize(Decimal(1), rounding=ROUND_HALF_EVEN)
        return cls(int(minor), currency)

    def to_decimal(self) -> Decimal:
        """Money(25050, "INR") -> Decimal("250.50")."""
        precision = get_currency_precision(self.currency)
        return Decimal(self.amount_minor).scaleb(-precision)

    # --- Arithmetic and comparison (same currency only) ----------------------

    def _check_same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise CurrencyMismatchError(
                f"Cannot combine {self.currency} and {other.currency}; "
                "convert one first"
            )

    def __add__(self, other: Money) -> Money:
        self._check_same_currency(other)
        return Money(self.amount_minor + other.amount_minor, self.currency)

    def __sub__(self, other: Money) -> Money:
        self._check_same_currency(other)
        return Money(self.amount_minor - other.amount_minor, self.currency)

    def __lt__(self, other: Money) -> bool:
        self._check_same_currency(other)
        return self.amount_minor < other.amount_minor

    # --- Display -------------------------------------------------------------

    def format(self, locale: str) -> str:
        """Money(25050, "INR").format("en-IN") -> "₹250.50".

        `locale` is a BCP 47 tag, as in config/countries.yaml (e.g. "en-IN").
        """
        return format_currency(
            self.to_decimal(),
            self.currency,
            locale=Locale.parse(locale, sep="-"),
        )

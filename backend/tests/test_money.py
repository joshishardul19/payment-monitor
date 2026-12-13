from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from payment_monitor.money import CurrencyMismatchError, Money

# Realistic amounts: up to 10^15 minor units (about ₹10 trillion). Decimal
# rounds beyond 28 digits, so unbounded integers would test Python, not us.
amounts = st.integers(min_value=-(10**15), max_value=10**15)
currencies = st.sampled_from(["INR", "SGD", "JPY"])


# --- Creating Money ----------------------------------------------------------


def test_stores_amount_and_currency() -> None:
    m = Money(25050, "INR")
    assert m.amount_minor == 25050
    assert m.currency == "INR"


@pytest.mark.parametrize("bad_amount", [250.5, Decimal("250.50"), "25050", True])
def test_rejects_non_integer_amounts(bad_amount: object) -> None:
    with pytest.raises(TypeError):
        Money(bad_amount, "INR")  # pyright: ignore[reportArgumentType]


@pytest.mark.parametrize("bad_currency", ["XYZ", "inr", "", "RUPEES"])
def test_rejects_unknown_currencies(bad_currency: str) -> None:
    with pytest.raises(ValueError):
        Money(100, bad_currency)


def test_is_immutable() -> None:
    m = Money(100, "INR")
    with pytest.raises(AttributeError):
        m.amount_minor = 200  # pyright: ignore[reportAttributeAccessIssue]


# --- Arithmetic --------------------------------------------------------------


def test_adds_same_currency() -> None:
    assert Money(100, "INR") + Money(250, "INR") == Money(350, "INR")


def test_subtracts_same_currency() -> None:
    assert Money(350, "SGD") - Money(100, "SGD") == Money(250, "SGD")


def test_subtraction_can_go_negative() -> None:
    # Money itself may be negative. "Transactions are positive" is a rule for
    # the Transaction model (Step 3), not for Money.
    assert Money(100, "INR") - Money(250, "INR") == Money(-150, "INR")


def test_adding_different_currencies_raises() -> None:
    with pytest.raises(CurrencyMismatchError):
        _ = Money(10000, "INR") + Money(10000, "SGD")


def test_subtracting_different_currencies_raises() -> None:
    with pytest.raises(CurrencyMismatchError):
        _ = Money(10000, "INR") - Money(10000, "SGD")


# --- Comparison --------------------------------------------------------------


def test_compares_same_currency() -> None:
    assert Money(100, "INR") < Money(200, "INR")
    assert Money(200, "INR") > Money(100, "INR")
    assert Money(100, "INR") <= Money(100, "INR")


def test_comparing_different_currencies_raises() -> None:
    with pytest.raises(CurrencyMismatchError):
        _ = Money(100, "INR") < Money(200, "SGD")


def test_equal_amounts_in_different_currencies_are_not_equal() -> None:
    # == answers "are these the same value?" (no), so it doesn't raise.
    # < asks "which is bigger?", which has no answer without an FX rate.
    assert Money(100, "INR") != Money(100, "SGD")


# --- Decimal conversion ------------------------------------------------------


def test_to_decimal() -> None:
    assert Money(25050, "INR").to_decimal() == Decimal("250.50")


def test_to_decimal_uses_currency_precision() -> None:
    # Yen ha s no minor unit: 500 means ¥500, not ¥5.00.
    assert Money(500, "JPY").to_decimal() == Decimal(500)


@pytest.mark.parametrize(
    ("amount", "expected_minor"),
    [
        (Decimal("250.50"), 25050),
        (Decimal("3.495"), 350),  # .5 rounds to the even neighbour: 350
        (Decimal("3.485"), 348),  # .5 rounds to the even neighbour: 348
        (Decimal("3.4951"), 350),  # more than half: rounds up
    ],
)
def test_from_decimal_rounds_half_to_even(amount: Decimal, expected_minor: int) -> None:
    assert Money.from_decimal(amount, "SGD") == Money(expected_minor, "SGD")


# --- Display -----------------------------------------------------------------


def test_formats_inr_for_india() -> None:
    assert Money(25050, "INR").format("en-IN") == "₹250.50"


def test_formats_inr_with_lakh_grouping() -> None:
    # 1,23,45,678.00 = 1 crore 23 lakh 45 thousand 678
    assert Money(1234567800, "INR").format("en-IN") == "₹1,23,45,678.00"


def test_formats_sgd_for_singapore() -> None:
    # In Singapore's own locale, the local dollar is just "$".
    assert Money(1200, "SGD").format("en-SG") == "$12.00"


# --- Properties (Hypothesis tries hundreds of random cases) ------------------


@given(a=amounts, b=amounts, currency=currencies)
def test_adding_then_subtracting_returns_original(
    a: int, b: int, currency: str
) -> None:
    assert Money(a, currency) + Money(b, currency) - Money(b, currency) == Money(
        a, currency
    )


@given(amount=amounts, currency=currencies)
def test_decimal_round_trip_is_lossless(amount: int, currency: str) -> None:
    m = Money(amount, currency)
    assert Money.from_decimal(m.to_decimal(), currency) == m

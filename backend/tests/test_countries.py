from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from payment_monitor.countries import (
    ConfigError,
    CountryConfig,
    PaymentKind,
    load_countries,
)
from payment_monitor.main import create_app
from payment_monitor.money import Money

# A small, valid config. Each "broken" test below changes one thing in it.
VALID = """\
payment_methods:
  cash: { label: Cash, kind: cash }
  upi: { label: UPI, kind: bank_transfer }
categories:
  food: { label: Food }
countries:
  IN:
    label: India
    currency: INR
    timezone: Asia/Kolkata
    locale: en-IN
    payment_methods: [cash, upi]
"""


def write_config(tmp_path: Path, text: str) -> Path:
    """Write `text` to a countries.yaml in this test's own temporary folder."""
    path = tmp_path / "countries.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def load_text(tmp_path: Path, text: str) -> CountryConfig:
    return load_countries(write_config(tmp_path, text))


# --- The real config ---------------------------------------------------------


def test_real_config_loads() -> None:
    config = load_countries()
    assert config.countries["IN"].currency == "INR"
    assert "nets" in config.countries["SG"].payment_methods
    assert config.payment_methods["upi"].kind == PaymentKind.BANK_TRANSFER
    assert config.payment_methods["apple_pay"].label == "Apple Pay"
    assert config.categories["food_and_drink"].label == "Food & drink"
    assert config.currencies == ("INR", "SGD")


def test_every_country_can_format_its_own_money() -> None:
    # Integration: countries.yaml and Money agree on currencies and locales.
    for country in load_countries().countries.values():
        assert Money(100, country.currency).format(country.locale)


# --- The test fixture itself -------------------------------------------------


def test_valid_example_loads(tmp_path: Path) -> None:
    # Proves the broken tests fail because of their one change, not because
    # VALID itself was wrong.
    config = load_text(tmp_path, VALID)
    assert config.countries["IN"].payment_methods == ("cash", "upi")


# --- Broken configs fail with a clear message --------------------------------


@pytest.mark.parametrize(
    ("old", "new", "expected_message"),
    [
        pytest.param(
            "currency: INR", "currency: XYZ", "unknown ISO 4217", id="unknown-currency"
        ),
        pytest.param(
            "    locale: en-IN\n", "", "countries.IN.locale", id="missing-field"
        ),
        pytest.param(
            "[cash, upi]", "[cash, venmo]", "venmo", id="undefined-payment-method"
        ),
        pytest.param(
            "Asia/Kolkata",
            "Asia/Atlantis",
            "unknown IANA time zone",
            id="bad-timezone",
        ),
        pytest.param("en-IN", "xx-XX", "unknown locale", id="bad-locale"),
        pytest.param("currency: INR", "curency: INR", "curency", id="typo-in-key"),
        pytest.param("  IN:", "  in:", "should match pattern", id="lowercase-code"),
        # PyYAML reads an unquoted NO as the boolean False ("the Norway problem").
        pytest.param("  IN:", "  NO:", "valid string", id="norway-problem"),
        pytest.param("[cash, upi]", "[cash, cash]", "duplicate", id="duplicate"),
        pytest.param("[cash, upi]", "[]", "at least 1", id="no-methods"),
        pytest.param(
            "kind: cash", "kind: barter", "payment_methods.cash.kind", id="bad-kind"
        ),
        pytest.param(
            "label: Food", 'label: ""', "categories.food.label", id="empty-label"
        ),
    ],
)
def test_broken_config_fails_clearly(
    tmp_path: Path, old: str, new: str, expected_message: str
) -> None:
    # Guard against a silent no-op: if `old` isn't in VALID, replace() would
    # change nothing and the test would check the wrong thing.
    assert old in VALID
    broken = VALID.replace(old, new)

    with pytest.raises(ConfigError) as error:
        load_text(tmp_path, broken)
    assert expected_message in str(error.value)


@pytest.mark.parametrize(
    ("text", "expected_message"),
    [
        pytest.param("", "valid dictionary", id="empty-file"),
        pytest.param("- just\n- a list\n", "valid dictionary", id="not-a-mapping"),
        pytest.param("countries: [unclosed", "not valid YAML", id="bad-yaml"),
    ],
)
def test_malformed_file_fails_clearly(
    tmp_path: Path, text: str, expected_message: str
) -> None:
    with pytest.raises(ConfigError) as error:
        load_text(tmp_path, text)
    assert expected_message in str(error.value)


def test_missing_file_fails_clearly(tmp_path: Path) -> None:
    with pytest.raises(ConfigError) as error:
        load_countries(tmp_path / "nope.yaml")
    assert "not found" in str(error.value)


def test_config_is_read_only(tmp_path: Path) -> None:
    config = load_text(tmp_path, VALID)
    with pytest.raises(ValueError):  # Pydantic's ValidationError is a ValueError
        config.countries["IN"].currency = "SGD"  # pyright: ignore[reportAttributeAccessIssue]


# --- Fail fast: the app won't start with a broken config ---------------------


def test_app_starts_with_valid_config(tmp_path: Path) -> None:
    app = create_app(write_config(tmp_path, VALID))
    assert TestClient(app).get("/health").status_code == 200


def test_app_refuses_to_start_with_broken_config(tmp_path: Path) -> None:
    broken = write_config(tmp_path, VALID.replace("INR", "XYZ"))
    with pytest.raises(ConfigError):
        create_app(broken)

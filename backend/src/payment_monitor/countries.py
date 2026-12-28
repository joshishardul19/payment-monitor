"""Country, payment-method and category rules, from config/countries.yaml (ADR-0002).

The file is validated as it loads. Any mistake (an unknown currency, a typo'd
key, an undefined payment method) raises ConfigError with a message naming the
problem, so the app fails at startup instead of misbehaving later.
"""

from enum import StrEnum
from pathlib import Path
from typing import Annotated, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import yaml
from babel import Locale, UnknownLocaleError
from babel.numbers import is_currency
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

# This file is backend/src/payment_monitor/countries.py; the repo root is three
# folders up. Step 3 makes this path configurable through settings.
DEFAULT_PATH = Path(__file__).resolve().parents[3] / "config" / "countries.yaml"

# ISO 3166 alpha-2, e.g. "IN", "SG"
CountryCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")]
# Lowercase keys, e.g. "upi", "apple_pay", "food_and_drink"
MethodKey = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]
CategoryKey = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]


class ConfigError(Exception):
    """The country config file is missing, unreadable or invalid."""


class PaymentKind(StrEnum):
    """What kind of payment a method is.

    This list lives in code, not config, because the app will behave
    differently per kind (e.g. only cards have a last-4-digits field).
    """

    CASH = "cash"
    CARD = "card"
    BANK_TRANSFER = "bank_transfer"
    WALLET = "wallet"


class PaymentMethod(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    label: str = Field(min_length=1)
    kind: PaymentKind


class Category(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    label: str = Field(min_length=1)


class Country(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    label: str = Field(min_length=1)
    currency: str
    timezone: str
    locale: str
    payment_methods: tuple[MethodKey, ...] = Field(min_length=1)

    @field_validator("currency")
    @classmethod
    def check_currency(cls, value: str) -> str:
        if not is_currency(value):
            raise ValueError(f"unknown ISO 4217 currency code {value!r}")
        return value

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ValueError(f"unknown IANA time zone {value!r}") from error
        return value

    @field_validator("locale")
    @classmethod
    def check_locale(cls, value: str) -> str:
        try:
            Locale.parse(value, sep="-")
        except (UnknownLocaleError, ValueError) as error:
            raise ValueError(f"unknown locale {value!r}") from error
        return value

    @field_validator("payment_methods")
    @classmethod
    def check_no_duplicates(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        duplicates = sorted({method for method in value if value.count(method) > 1})
        if duplicates:
            raise ValueError(f"duplicate payment methods: {', '.join(duplicates)}")
        return value


class CountryConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    payment_methods: dict[MethodKey, PaymentMethod] = Field(min_length=1)
    categories: dict[CategoryKey, Category] = Field(min_length=1)
    countries: dict[CountryCode, Country] = Field(min_length=1)

    @property
    def currencies(self) -> tuple[str, ...]:
        """Every currency in use, once each, even if countries share one."""
        return tuple(dict.fromkeys(c.currency for c in self.countries.values()))

    def locale_for_currency(self, currency: str) -> str:
        """How to format a total that isn't tied to one country, e.g. INR -> en-IN.

        If countries share a currency, the last one in the file decides.
        """
        locales = {c.currency: c.locale for c in self.countries.values()}
        return locales[currency]

    @model_validator(mode="after")
    def check_methods_are_defined(self) -> Self:
        # Needs both sections, so it runs after the fields are validated.
        for code, country in self.countries.items():
            undefined = [
                m for m in country.payment_methods if m not in self.payment_methods
            ]
            if undefined:
                raise ValueError(
                    f"countries.{code}.payment_methods: {', '.join(undefined)} "
                    "not defined under payment_methods"
                )
        return self


def load_countries(path: Path = DEFAULT_PATH) -> CountryConfig:
    """Read and validate the country config. Raises ConfigError if it's wrong."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ConfigError(f"Config file not found or unreadable: {path}") from error

    try:
        # safe_load only builds plain data (dicts, lists, strings, numbers).
        # yaml.load can build arbitrary Python objects: never use it.
        data = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ConfigError(f"{path} is not valid YAML:\n{error}") from error

    try:
        return CountryConfig.model_validate(data)
    except ValidationError as error:
        raise ConfigError(f"Invalid config in {path}:\n{error}") from error

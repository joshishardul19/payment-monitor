"""Repeatable demo data for the three PRD personas (FR-06).

The same seed always produces identical rows: all randomness comes from one
random.Random(seed), and the data ends on a fixed date, not the real today.

Countries, currencies, time zones and payment methods all come from
countries.yaml. This file only describes the people and their habits.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from random import Random
from zoneinfo import ZoneInfo

from sqlalchemy import delete
from sqlalchemy.orm import Session

from payment_monitor.countries import CountryConfig
from payment_monitor.models import Account, Direction, Status, Transaction, User
from payment_monitor.money import Money

# A fixed "today", so the same seed gives the same dates on any day you run it.
END = datetime(2026, 12, 1, tzinfo=UTC)
DAYS = 90
INCOME_CATEGORY = "income"


# --- What a persona looks like -------------------------------------------------


@dataclass(frozen=True)
class City:
    name: str
    lat: float
    lng: float


@dataclass(frozen=True)
class AccountSpec:
    country: str
    payment_method: str
    display_label: str  # masked: never a full card number or UPI ID


@dataclass(frozen=True)
class Habit:
    """Something a person spends on, e.g. coffee most mornings."""

    country: str
    category: str
    merchants: tuple[str, ...]
    min_major: int  # in whole rupees/dollars, for readability
    max_major: int
    chance_per_day: float  # 0.9 = on 9 days out of 10


@dataclass(frozen=True)
class Income:
    """Money in on the 1st of each month (salary, allowance)."""

    country: str
    payment_method: str
    merchant_name: str
    amount_major: int


@dataclass(frozen=True)
class Trip:
    country: str
    start_day: int  # days after the data starts
    length_days: int


@dataclass(frozen=True)
class Persona:
    name: str
    home_country: str
    cities: dict[str, City]  # where they spend, per country
    accounts: tuple[AccountSpec, ...]
    habits: tuple[Habit, ...]
    income: Income
    failure_rate: float  # share of payments that fail
    trips: tuple[Trip, ...] = ()

    def country_on(self, day_index: int) -> str:
        for trip in self.trips:
            if trip.start_day <= day_index < trip.start_day + trip.length_days:
                return trip.country
        return self.home_country


# --- The three personas from the PRD -------------------------------------------

BENGALURU = City("Bengaluru", 12.9716, 77.5946)
CHENNAI = City("Chennai", 13.0827, 80.2707)
SINGAPORE = City("Singapore", 1.3521, 103.8198)

ASHA = Persona(
    name="Asha",
    home_country="IN",
    cities={"IN": BENGALURU},
    accounts=(
        AccountSpec("IN", "upi", "UPI •• asha@"),
        AccountSpec("IN", "cash", "Cash"),
    ),
    habits=(
        Habit(
            "IN",
            "food_and_drink",
            ("Chai Point", "Campus Canteen", "Third Wave Coffee"),
            20,
            250,
            0.9,
        ),
        Habit("IN", "transport", ("Namma Yatri", "Rapido", "BMTC Bus"), 15, 200, 0.6),
        Habit("IN", "groceries", ("BigBasket", "Zepto", "More"), 150, 1200, 0.25),
        Habit("IN", "entertainment", ("BookMyShow", "Spotify"), 99, 500, 0.08),
    ),
    income=Income("IN", "upi", "Allowance from parents", 8000),
    failure_rate=0.08,  # the PRD: "spot failed UPI payments"
)

MEI = Persona(
    name="Mei",
    home_country="SG",
    cities={"SG": SINGAPORE},
    accounts=(
        AccountSpec("SG", "paynow", "PayNow •• 8123"),
        AccountSpec("SG", "card", "Visa •• 4242"),
        AccountSpec("SG", "apple_pay", "Apple Pay •• 4242"),
    ),
    habits=(
        Habit(
            "SG",
            "food_and_drink",
            ("Ya Kun Kaya Toast", "Toast Box", "Hawker centre"),
            3,
            25,
            0.9,
        ),
        Habit("SG", "transport", ("Grab", "SimplyGo MRT"), 2, 30, 0.7),
        Habit(
            "SG",
            "groceries",
            ("FairPrice", "Cold Storage", "Sheng Siong"),
            20,
            150,
            0.3,
        ),
        Habit("SG", "shopping", ("Uniqlo", "Shopee", "Lazada"), 15, 200, 0.1),
        Habit("SG", "subscriptions", ("Netflix", "Singtel"), 15, 60, 0.03),
    ),
    income=Income("SG", "paynow", "Salary: Acme Pte Ltd", 6500),
    failure_rate=0.02,
)

RAVI = Persona(
    name="Ravi",
    home_country="SG",
    cities={"SG": SINGAPORE, "IN": CHENNAI},
    accounts=(
        AccountSpec("SG", "card", "Mastercard •• 5100"),
        AccountSpec("SG", "paynow", "PayNow •• 9456"),
        AccountSpec("SG", "nets", "NETS •• 3381"),
        AccountSpec("SG", "paypal", "PayPal •• ravi@"),
        AccountSpec("IN", "upi", "UPI •• ravi@"),
        AccountSpec("IN", "cash", "Cash"),
        AccountSpec("IN", "card", "RuPay •• 7788"),
    ),
    habits=(
        Habit(
            "SG",
            "food_and_drink",
            ("Kopitiam", "Starbucks", "Hawker centre"),
            4,
            30,
            0.8,
        ),
        Habit("SG", "transport", ("Grab", "SimplyGo MRT"), 2, 35, 0.6),
        Habit("SG", "groceries", ("FairPrice", "Giant"), 25, 180, 0.25),
        Habit("SG", "shopping", ("Amazon.sg", "Courts"), 20, 300, 0.08),
        Habit(
            "IN",
            "food_and_drink",
            ("Saravana Bhavan", "Murugan Idli Shop"),
            40,
            600,
            0.9,
        ),
        Habit("IN", "transport", ("Ola", "Chennai Metro"), 30, 500, 0.8),
        Habit("IN", "shopping", ("Pothys", "Nalli Silks"), 500, 15000, 0.3),
    ),
    income=Income("SG", "paynow", "Salary: Lion City Tech Pte Ltd", 7200),
    failure_rate=0.02,
    trips=(Trip("IN", start_day=50, length_days=12),),  # visiting family in India
)

PERSONAS = (ASHA, MEI, RAVI)


# --- Checking personas against the config --------------------------------------


def check_personas(personas: tuple[Persona, ...], config: CountryConfig) -> None:
    """Fail early if a persona uses something the config doesn't allow."""
    for p in personas:
        countries_used = {p.home_country, p.income.country}
        countries_used |= {a.country for a in p.accounts}
        countries_used |= {h.country for h in p.habits}
        countries_used |= {t.country for t in p.trips}
        for code in sorted(countries_used):
            if code not in config.countries:
                raise ValueError(f"{p.name}: country {code} is not in the config")
            if code not in p.cities:
                raise ValueError(f"{p.name}: no city given for {code}")

        for a in p.accounts:
            allowed = config.countries[a.country].payment_methods
            if a.payment_method not in allowed:
                raise ValueError(
                    f"{p.name}: payment method {a.payment_method!r} is not allowed "
                    f"in {a.country} (allowed: {', '.join(allowed)})"
                )

        for category in sorted({INCOME_CATEGORY} | {h.category for h in p.habits}):
            if category not in config.categories:
                raise ValueError(
                    f"{p.name}: category {category!r} is not in the config"
                )

        for h in p.habits:
            if not any(a.country == h.country for a in p.accounts):
                raise ValueError(f"{p.name}: no account to pay for {h.category}")

        methods = {(a.country, a.payment_method) for a in p.accounts}
        if (p.income.country, p.income.payment_method) not in methods:
            raise ValueError(f"{p.name}: income account is not one of their accounts")


# --- Generating the data -------------------------------------------------------


@dataclass(frozen=True)
class SeedSummary:
    users: int
    accounts: int
    transactions: int


def seed_database(
    session: Session,
    config: CountryConfig,
    seed: int,
    personas: tuple[Persona, ...] = PERSONAS,
) -> SeedSummary:
    """Delete ALL users, accounts and transactions, then add fresh demo data.

    The caller commits. Running it again with the same seed gives the same rows.
    """
    check_personas(personas, config)
    rng = Random(seed)

    # Wipe and refill: children first, because of the foreign keys.
    session.execute(delete(Transaction))
    session.execute(delete(Account))
    session.execute(delete(User))

    account_count = 0
    transaction_count = 0
    for persona in personas:
        user = User(
            name=persona.name,
            home_country=persona.home_country,
            home_currency=config.countries[persona.home_country].currency,
        )
        session.add(user)
        session.flush()  # gives user an id

        accounts = [
            Account(
                user_id=user.id,
                country=spec.country,
                currency=config.countries[spec.country].currency,
                payment_method=spec.payment_method,
                display_label=spec.display_label,
            )
            for spec in persona.accounts
        ]
        session.add_all(accounts)
        session.flush()  # gives each account an id
        account_count += len(accounts)

        transactions = generate_transactions(persona, user, accounts, config, rng)
        session.add_all(transactions)
        transaction_count += len(transactions)

    session.flush()
    return SeedSummary(len(personas), account_count, transaction_count)


def generate_transactions(
    persona: Persona,
    user: User,
    accounts: list[Account],
    config: CountryConfig,
    rng: Random,
) -> list[Transaction]:
    start = (END - timedelta(days=DAYS)).date()
    transactions: list[Transaction] = []

    for day_index in range(DAYS):
        day = start + timedelta(days=day_index)
        country = persona.country_on(day_index)
        recent = day_index >= DAYS - 2  # the last 2 days can still be pending

        if day.day == 1:
            income = persona.income
            salary = Decimal(income.amount_major)
            account = next(
                a
                for a in accounts
                if (a.country, a.payment_method)
                == (income.country, income.payment_method)
            )
            transactions.append(
                make_transaction(
                    user=user,
                    account=account,
                    amount=Money.from_decimal(salary, account.currency),
                    direction=Direction.CREDIT,
                    merchant_name=income.merchant_name,
                    category=INCOME_CATEGORY,
                    status=Status.SUCCESS,
                    occurred_at=local_time(day, 9, 0, config, income.country),
                    city=persona.cities[income.country],
                    rng=rng,
                )
            )

        local_accounts = [a for a in accounts if a.country == country]
        for habit in persona.habits:
            if habit.country != country or rng.random() >= habit.chance_per_day:
                continue

            account = rng.choice(local_accounts)
            major = Decimal(rng.randint(habit.min_major * 100, habit.max_major * 100))
            amount = Money.from_decimal(major / 100, account.currency)
            if rng.random() < 0.01:  # rare big outliers, for M5's anomaly detection
                amount = Money(amount.amount_minor * 10, amount.currency)

            transactions.append(
                make_transaction(
                    user=user,
                    account=account,
                    amount=amount,
                    direction=Direction.DEBIT,
                    merchant_name=rng.choice(habit.merchants),
                    category=habit.category,
                    status=pick_status(rng, persona.failure_rate, recent),
                    occurred_at=local_time(
                        day, rng.randint(7, 22), rng.randint(0, 59), config, country
                    ),
                    city=persona.cities[country],
                    rng=rng,
                )
            )

    return transactions


def pick_status(rng: Random, failure_rate: float, recent: bool) -> Status:
    roll = rng.random()
    if recent and roll < 0.3:
        return Status.PENDING
    if roll < failure_rate:
        return Status.FAILED
    return Status.SUCCESS


def local_time(
    day: date, hour: int, minute: int, config: CountryConfig, country: str
) -> datetime:
    """A wall-clock time in the country's time zone (from the config)."""
    zone = ZoneInfo(config.countries[country].timezone)
    return datetime.combine(day, time(hour, minute), tzinfo=zone)


def make_transaction(
    *,
    user: User,
    account: Account,
    amount: Money,
    direction: Direction,
    merchant_name: str,
    category: str,
    status: Status,
    occurred_at: datetime,
    city: City,
    rng: Random,
) -> Transaction:
    return Transaction(
        user_id=user.id,
        account_id=account.id,
        amount_minor=amount.amount_minor,
        currency=amount.currency,
        direction=direction,
        merchant_name=merchant_name,
        category=category,
        status=status,
        occurred_at=occurred_at,
        country=account.country,
        city=city.name,
        # Spread points around the city centre (about ±5 km).
        lat=round(city.lat + rng.uniform(-0.05, 0.05), 5),
        lng=round(city.lng + rng.uniform(-0.05, 0.05), 5),
    )

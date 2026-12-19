# ADR-0004: Store money as whole numbers of minor units

- Status: Proposed
- Date: 2026-12-02
- Amended by: ADR-0006 (the backend, not the frontend, formats amounts)

## Context

The app shows amounts in INR and SGD, converts between them and adds them
into totals. Numbers stored as binary floating point are not exact:
`0.1 + 0.2` gives `0.30000000000000004`. These small errors add up, so
totals and category breakdowns stop matching. The PRD requires totals to
match to the minor unit (paisa or cent).

A second risk is adding amounts in different currencies by mistake, for
example ₹100 + S$100 = "200".

## Options considered

1. **Floats** (`250.50`). Simple, but inexact.
2. **Decimal values** (`Decimal("250.50")`). Exact, but the currency is a
   separate field that code can forget to check.
3. **Integer minor units plus an ISO 4217 currency code**
   (`25050`, `"INR"`). Exact, and the currency always travels with the amount.

## Decision

We use option 3.

- The database stores `amount_minor` (integer) and `currency` (ISO 4217
  code such as `INR`, `SGD`). ₹250.50 is stored as `25050` + `INR`.
- Code passes amounts as a `Money(amount_minor, currency)` value, never a
  bare number. Adding or comparing two `Money` values with different
  currencies raises an error.
- The number of decimal places comes from currency data, not from the code.
  INR and SGD both use 2, but some currencies (for example JPY) use 0.
- Currency conversion uses Python's `Decimal` type, and exchange rates are
  stored as exact decimal strings. The result is rounded **once**, at the
  end, using round-half-even ("banker's rounding"). For example,
  25,050 paise × 0.013961 = 349.72 cents, which rounds to 350 cents (S$3.50).
- The original amount is never overwritten. Converted amounts are worked
  out when data is read, and they record the rate and its date.
- The API sends amounts as integers with their currency. The frontend
  formats them with `Intl.NumberFormat`; it never does arithmetic on
  formatted strings. (Changed by ADR-0006: the backend sends the formatted
  text as well, and the frontend shows it.)

## Consequences

- Totals are exact, and property-based tests (Hypothesis) can prove it.
- Mixing currencies by mistake fails loudly instead of giving a wrong total.
- Every amount must be formatted for display (`25050` → `₹250.50`), so we
  need one shared formatting helper on each side.
- Everyone working on the code must know this rule. That is why this ADR
  exists.

# ADR-0006: The backend formats money for display

- Status: Proposed
- Date: 2026-12-19
- Amends: ADR-0004 (its last Decision bullet: who formats amounts)

## Context

ADR-0004 planned for the API to send `amount_minor` + `currency` and for the
frontend to format them with `Intl.NumberFormat`. While building M2 we found
two problems with that plan:

- The backend already formats money: `Money.format(locale)` uses Babel, with
  the locale from the country config, and it is tested. Formatting again in
  the browser means two sets of rules that can disagree, for example on
  currency symbols (`$` or `S$`) or Indian digit grouping (`1,00,000`).
- The frontend would need each country's locale too, which means either a
  copy of the country config or one more API call.

## Options considered

1. **Frontend formats** with `Intl.NumberFormat` (the ADR-0004 plan). No
   extra bytes in the API, but the formatting rules live in two places.
2. **Backend formats**, and sends the formatted text next to the raw
   numbers. One set of rules, tested once.
3. **A shared formatting library** used by both sides. Not possible with a
   Python backend and a TypeScript frontend without extra tooling.

## Decision

We use option 2.

- Every amount in the API is an object:
  `{"minor": 25050, "currency": "INR", "display": "₹250.50"}`.
- `display` is made by `Money.format()` with the locale of the
  **transaction's country** (from `config/countries.yaml`).
- The frontend shows `display` as it is. It may add a sign (`+` for money
  coming in) but never changes the number.
- Sorting, totals and any other maths use `minor` and `currency`, never
  `display`.

## Consequences

- One place to fix or test money formatting: `money.py` and its tests.
- Responses are a little bigger (one short string per amount).
- If we later want a user's own locale (for example an Indian user abroad
  who prefers `en-IN` for everything), the backend changes, not the
  frontend.
- Converted amounts in M4 follow the same shape, so they get a `display`
  too.

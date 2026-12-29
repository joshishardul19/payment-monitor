# Architecture

The app is a React web frontend that talks to a FastAPI backend over
HTTP/JSON. The backend owns all data and rules: it reads transactions from
SQLite, reads country rules from a config file, and fetches exchange rates
from a free external API. From milestone M5, an AI agent answers questions
by calling the backend's read-only tools.

## System overview

```mermaid
flowchart LR
    user((User))

    subgraph app["Payment Monitor"]
        fe["Frontend<br/>React + TypeScript"]
        api["Backend API<br/>FastAPI"]
        db[("Database<br/>SQLite, later PostgreSQL")]
        cfg["Country config<br/>config/countries.yaml"]
        agent["AI agent<br/>(milestone M5)"]
    end

    subgraph ext["External services"]
        fx["Exchange rates<br/>Frankfurter, fallback ExchangeRate-API"]
        llm["LLM provider<br/>Claude API (M5)"]
    end

    user --> fe
    fe -->|"HTTP / JSON"| api
    api --> db
    api --> cfg
    api -->|"daily rates, cached"| fx
    fe -.->|"questions (M5)"| api
    api -.-> agent
    agent -.->|"read-only tools"| api
    agent -.-> llm
```

Solid lines exist from M2. Dashed lines arrive with the AI agent in M5.

## Components

| Component | What it does | Built in |
| --- | --- | --- |
| Frontend | Shows the transaction widget, filters and summaries; shows amounts as the backend formatted them (ADR-0006); never does money arithmetic | M2–M3 |
| Backend API | Serves transactions and summaries for one user at a time; validates all input; converts currencies | M2–M4 |
| Database | Stores users, accounts, transactions and cached exchange rates | M2 |
| Country config | Lists each country's currency, time zone, locale and payment methods, and the spending categories, so a new country needs no code change | M1–M4 |
| Exchange-rate provider | Supplies daily rates behind an `FxRateProvider` interface, so providers can be swapped | M4 |
| AI agent | Answers spending questions using only data from the backend's read-only tools | M5 |

## Key flows

**Loading the widget (FR-01)**

1. The frontend calls `GET /api/users/{user_id}/transactions?limit=10` for
   the current user.
2. The backend reads that user's transactions from the database, newest first.
3. Each amount is returned as `{minor, currency, display}` (ADR-0004,
   ADR-0006). `display` is formatted with the locale of the transaction's
   country. From M4, a converted amount in the user's home currency is added
   when the currencies differ.
4. The frontend shows `display` as it is.

**Filtering transactions (FR-02)**

1. The frontend calls `GET /api/options` for the dropdown choices, which come
   from the country config.
2. The chosen filters are kept in the page's URL, so a refresh or a link shows
   the same view. The frontend sends them on as query parameters, for example
   `?status=failed&date_from=2026-10-22`.
3. The backend rejects unknown values (422), then filters in the database.
4. Dates mean the local day in each transaction's country, so each country
   gets its own start and end time in UTC.

**Summing up spending (FR-04)**

1. The frontend calls `GET /api/users/{user_id}/summary` with a period (day,
   week or month) and any date inside it.
2. The backend adds up the user's successful payments going out, using the same
   local days as the filters.
3. It returns one block per currency: a total, split by category and by payment
   method. Both splits add up to the total exactly.

**Converting a currency (FR-03)**

1. The backend looks for a cached rate for that currency pair and date.
2. If none is cached, it asks the primary provider (Frankfurter), then the
   fallback (ExchangeRate-API), and caches the result.
3. If both fail, it uses the last cached rate and shows its date.

## Rules every component follows

- **Money:** integer minor units plus an ISO 4217 code; round once, at the
  end ([ADR-0004](adr/0004-money-as-integer-minor-units.md)).
- **Time:** stored in UTC; shown, and filtered by day, in the transaction
  country's time zone.
- **Privacy:** every query is scoped to the current user. One test checks every
  user endpoint, including new ones (`backend/tests/test_privacy.py`).
- **Secrets:** API keys live in `.env`, which is never committed.
- **Country rules:** come from `config/countries.yaml`, never from
  `if country == ...` in code.

## Related documents

- [Product requirements (PRD)](PRD.md)
- [Architecture Decision Records](adr/README.md)

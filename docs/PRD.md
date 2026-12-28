# Multi-Currency Payment Monitor

Dec 1, 2026 · @Shardul · Last updated Dec 27, 2026

## Summary

We will build a web app that shows each user's transactions in one widget, across currencies and payment methods, with an AI assistant that explains their spending. Version 1 covers India (INR) and Singapore (SGD) and uses seeded dummy data. Adding a country is a configuration change, not a code change.

| Field | Value |
| --- | --- |
| Version | 0.6 |
| Status | Approved (Dec 4, 2026) |
| Product owner | @Shardul |
| Platform | Web app for desktop and mobile browsers; the widget is a card on the dashboard |
| Source of truth | This file (`docs/PRD.md`). Changes go through pull requests |
| Data | Dummy data only; no real bank, card or wallet connections |
| Countries in v1 | India, Singapore |

## Problem statement

People who pay in more than one way, or in more than one country, have no single view of where their money goes. In India one person may pay by UPI, card and cash in the same day. In Singapore the same person may use PayNow, a card, Apple Pay and PayPal.

Each method has its own app and statement, amounts come in different currencies, and cash leaves no record at all. So users can't easily answer "How much did I spend this month, in my home currency, and on what?" without keeping a spreadsheet by hand.

## Goals, non-goals and success metrics

Version 1 succeeds when one user can see correct totals across both countries and ask the assistant about them.

**Goals**

1. One view of all of a user's transactions across supported countries, currencies and payment methods.
2. Correct money. Every amount is shown in its original currency, and converted to the user's home currency when needed, with the rate shown.
3. Plain-English analysis from an AI assistant that only uses the user's own data.
4. A new country can be added through configuration, without code changes.

**Non-goals for v1**

- Real bank, card, UPI or wallet connections. Dummy data only.
- Moving money, paying bills or starting payments. The app only reads.
- Real sign-in. v1 uses a fixed set of demo users with a user switcher.
- Native mobile apps or phone home-screen widgets.
- Budgets, savings goals or tax reports.
- Countries other than India and Singapore.

**Success metrics**

| Metric | Target |
| --- | --- |
| Money correctness | Totals match to the minor unit (paisa or cent) in every test |
| Widget load time | Under 1 s at p95 for a user with 1,000 transactions, running locally |
| Adding a country | A third country (for example Malaysia, MYR) added through config only, in under 30 minutes |
| Assistant accuracy | At least 18 of 20 questions in a fixed evaluation set answered correctly |
| Backend test coverage | At least 80% of lines |
| Build health | Every merge to the main branch passes lint and tests in CI |

## Target users

Three fictional personas cover the cases v1 must handle. The cross-border user is the hardest, so the design is tested against them first.

| Persona | Country | Home currency | Typical methods | Main need |
| --- | --- | --- | --- | --- |
| Asha, student in Bengaluru | India | INR | UPI, cash | See many small daily spends; spot failed UPI payments |
| Mei, professional in Singapore | Singapore | SGD | PayNow, card, Apple Pay | Monthly spend by category |
| Ravi, works in Singapore and visits family in India | India and Singapore | SGD | All methods in both countries | One combined view in SGD, with India trips shown separately |

The dummy-data generator will create at least one user of each persona.

## Markets, currencies and payment methods

v1 supports 2 countries and 7 distinct payment methods. Each method belongs to one of 4 method types, so analysis works the same way in every country.

**Countries**

| Country | ISO code | Currency | Minor unit | Time zone | Display example |
| --- | --- | --- | --- | --- | --- |
| India | IN | INR (₹) | 2 decimals (paise) | Asia/Kolkata, UTC+5:30 | ₹1,23,456.78 (lakh grouping) |
| Singapore | SG | SGD (S$) | 2 decimals (cents) | Asia/Singapore, UTC+8 | S$123,456.78 |

**Payment methods**

| Method | Countries | Method type | What we store |
| --- | --- | --- | --- |
| Cash | IN, SG | cash | Entered by the user; no external record exists |
| Card (debit or credit) | IN, SG | card | Card network and last 4 digits only |
| UPI | IN | bank\_transfer | Masked UPI ID, for example a•••@okbank |
| PayNow | SG | bank\_transfer | Masked proxy (mobile number or UEN) |
| NETS | SG | card | NETS card (last 4 digits) or NETS QR; no full card number |
| Apple Pay | SG | wallet | Underlying card network and last 4 digits, if known |
| PayPal | SG | wallet | Masked account email |

**Adding a country**

Country rules live in one configuration file, never in code. A rule like `if country == "IN"` is not allowed anywhere in the codebase.

```yaml
countries:
  IN:
    label: India
    currency: INR
    timezone: Asia/Kolkata
    locale: en-IN
    payment_methods: [cash, card, upi]
  SG:
    label: Singapore
    currency: SGD
    timezone: Asia/Singapore
    locale: en-SG
    payment_methods: [cash, card, paynow, nets, apple_pay, paypal]
```

## Functional requirements

Seven Must stories make up the MVP. Should and Could stories follow in later milestones. Priorities use MoSCoW and can be changed in the Priority column.

| ID | Priority | User story | Acceptance criteria |
| --- | --- | --- | --- |
| FR-01 | Must | As a user, I see my 10 most recent transactions in a widget | Newest first; each row shows amount, currency, merchant, method, status and local time; amounts formatted in their own currency and locale |
| FR-02 | Must | As a user, I can filter by country, currency, method, category, status and date range | Filters combine; results update in under 500 ms |
| FR-03 | Must | As a user, I see totals converted to my home currency | Converted amounts are marked “≈” and show the rate and its date; the original amount is always visible |
| FR-04 | Must | As a user, I see spending by category and by payment method for a day, week or month | Category totals add up to the overall total exactly |
| FR-05 | Must | As a demo user, I can switch between seeded users | Each user sees only their own transactions, and an automated test checks this |
| FR-06 | Must | As a developer, I can regenerate the same dummy data from a seed | The same seed always produces identical rows |
| FR-07 | Must | As a user, I can add a cash transaction by hand | Amount must be above zero; currency must match the chosen country |
| FR-08 | Should | As a user, I see failed and pending payments highlighted | Status shown with text and icon, not colour alone |
| FR-09 | Should | As a user, I can ask the assistant about my spending in plain English | Answers cite the transactions or totals used; the assistant never invents a transaction |
| FR-10 | Should | As a user, I am alerted to unusual transactions | Flags a payment over 3× my usual amount at that merchant or category |
| FR-11 | Could | As a user, I see a map of where my transactions happened | Pins grouped by city; tapping a pin lists its transactions. Location (city, lat, lng) is stored on every transaction from M2, so the map can be added later |
| FR-12 | Could | As a user, I can export filtered transactions to CSV | Export matches the filtered list exactly |
| FR-13 | Won't (v1) | As a user, I connect my real bank, UPI or card accounts | Out of scope for v1 |

## Data model (draft)

Money is stored as a whole number of minor units together with its ISO 4217 currency code. Conversions are worked out when data is read, from a stored exchange rate. The original amount is never overwritten.

| Entity | Key fields | Notes |
| --- | --- | --- |
| User | id, name, home\_country, home\_currency | Demo users in v1. The user picks their home currency at setup; there is no default |
| Account | id, user\_id, country, currency, payment\_method, display\_label | One per payment instrument; label is masked, for example “Visa •• 4242” |
| Transaction | id, user\_id, account\_id, amount\_minor, currency, direction, merchant\_name, category, status, occurred\_at, country, city, lat, lng | direction = debit (spending) or credit (incoming money such as salary or refunds); both are stored and generated, and the v1 UI focuses on spending. status = success, pending or failed |
| FxRate | base, quote, rate, as\_of\_date, source | rate stored as an exact decimal, never a float |
| Country config | code, label, currency, timezone, locale, payment\_methods | A YAML file in v1, not a database table. The same file lists the payment methods and categories with their labels |

**Rules**

- **Whole numbers for money.** ₹250.50 is stored as `amount_minor = 25050` with `currency = "INR"`. Floats are never used, because `0.1 + 0.2` is not exactly `0.3` in floating point.
- **Currency travels with the amount.** Code passes a `Money(amount_minor, currency)` value, never a bare number. Adding INR to SGD without converting first raises an error.
- **Round once, at the end.** Conversion uses exact decimal arithmetic and rounds only when the final result is produced. The rounding rule is recorded in an Architecture Decision Record (ADR).
- **Times in UTC.** `occurred_at` is stored in UTC and shown in the transaction country's time zone. A date filter uses the same local day, so it always matches the date on screen.
- **What counts as spending.** Successful payments going out. Failed and pending payments don't count, and neither does incoming money.
- **No sensitive identifiers.** Full card numbers, CVVs and unmasked UPI IDs are never stored or logged.

**Example transaction (API response)**

```json
{
  "id": "txn_01J9…",
  "user_id": "usr_ravi",
  "amount": { "minor": 25050, "currency": "INR", "display": "₹250.50" },
  "converted": { "minor": 350, "currency": "SGD", "display": "≈ S$3.50", "rate": "0.013961", "rate_date": "2026-12-01" },
  "direction": "debit",
  "merchant_name": "Chai Point",
  "category": "food_and_drink",
  "payment_method": { "key": "upi", "label": "UPI" },
  "status": "success",
  "occurred_at": "2026-11-30T03:15:00Z",
  "location": { "country": "IN", "city": "Bengaluru", "time_zone": "Asia/Kolkata" }
}
```

The rate in this example is the Frankfurter INR→SGD rate for 1 Dec 2026: 25,050 paise × 0.013961 = 349.72 cents, which rounds to S$3.50.

## Non-functional requirements

The data is dummy, but the app is built as if it held real payment data, so the habits carry over to real projects.

| Area | Requirement |
| --- | --- |
| Security | No secrets in code or git; keys live in `.env` and secret scanning runs in CI. No card numbers or CVVs stored; UPI IDs, phone numbers and emails are masked |
| Privacy | A user can read only their own data. Every API query is scoped to that user, and tests check it |
| Correctness | All money arithmetic uses whole minor units or exact decimals. Property-based tests cover conversion and totals |
| Performance | Transaction list API under 300 ms at p95 locally, for a user with 10,000 transactions |
| Resilience | If the exchange-rate API is down, show the last known rate with its date. If the AI provider is down, the assistant shows a clear message and the rest of the app keeps working |
| Accessibility | Meets WCAG 2.2 AA: works with a keyboard, has screen-reader labels, and never uses colour as the only signal |
| Localisation | Currency, number and date formats come from the locale (en-IN, en-SG), never hand-written |
| Cost | $0 a month in development, apart from AI usage, which has a monthly spending cap |
| Maintainability | Lint, format and type checks run on every commit. Each major decision is recorded in an ADR |

## External APIs to evaluate

v1 needs only two external services: exchange rates and an AI model. A tracking app *reads* data, so payment gateways such as Razorpay or Stripe, which *take* payments, are not what we need. Real transaction feeds come from account-aggregation APIs, and those are out of scope for v1.

**First test (spike) results, 1 Dec 2026: rate for 1 SGD in INR**

| Provider                                                                                                             | Cost and key                         | Result | Response time | Data date  | Notes                                                                                                            |
| -------------------------------------------------------------------------------------------------------------------- | ------------------------------------ | ------ | ------------- | ---------- | ---------------------------------------------------------------------------------------------------------------- |
| [Frankfurter](https://api.frankfurter.dev/v1/latest?base=SGD&symbols=INR)                                            | Free, open source, no key            | 71.629 | 0.57 s        | 2026-12-01 | Based on European Central Bank (ECB) reference rates; weekdays only; can be self-hosted. **Recommended primary** |
| [ExchangeRate-API open access](https://open.er-api.com/v6/latest/SGD)                                                | Free, no key, rate-limited           | 71.477 | 0.93 s        | 2026-12-01 | Daily update; [terms](https://www.exchangerate-api.com/terms) require attribution. **Recommended fallback**      |
| [fawazahmed0 currency-api](https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/sgd.min.json) | Free, open source, served from a CDN | 71.749 | 0.06 s        | 2026-11-30 | Fastest, but a community project; one day behind in this test                                                    |

The three rates are within 0.4% of each other, which is fine for spending analysis. All three return INR and SGD.

**Other services**

| Need | Candidate | Cost | Status |
| --- | --- | --- | --- |
| AI model (assistant) | Claude API (Anthropic) | Paid per token; we set a monthly spending cap | Spike in milestone 5 (agent): check tool-use quality and cost per question |
| AI model (offline dev) | Ollama with an open-weight model | Free, runs on your machine | Fallback for offline or zero-cost testing |
| Map (FR-11) | Leaflet with OpenStreetMap tiles | Free, open source | Spike when FR-11 is scheduled; follow the OSM tile usage policy |
| Real data, India (later) | Account Aggregator framework, through providers such as Setu or Finvu | Sandbox access; check terms | Research only; consent-based and regulated by RBI |
| Real data, Singapore (later) | Not yet identified | Unknown | Open question: no open developer API for personal transaction data is known yet |

**How every API is tested (the spike process)**

1. Call it with `curl` and save a sample response in `docs/spikes/`.
2. Check that it covers INR and SGD, and compare its rate with a second source.
3. Read the terms: licence, attribution, rate limits and uptime.
4. Hide it behind an interface (`FxRateProvider`) so we can swap providers without touching the rest of the code.
5. Record the decision in an ADR.

## Recommended tools, ranked

Every 1st choice is open source or has a free tier. Each category is ranked on usability (documentation, learning curve, community help) and software integrity (maturity, active maintenance, security record, licence). Rows are ordered by when we need the tool, starting with the most essential.

| Category                              | 1st choice                                    | 2nd                              | 3rd                        | Why the 1st wins                                                                                                          |
| ------------------------------------- | --------------------------------------------- | -------------------------------- | -------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Version control and code hosting      | Git + GitHub (free)                           | GitLab                           | Bitbucket                  | Industry standard; Issues, Actions and Dependabot in one place                                                            |
| Backend language                      | Python 3.14, pinned per project               | TypeScript (Node.js)             | Go                         | Best ecosystem for AI agents and data; easy to read. Your machine has 3.15, which is very new, and some libraries may lag |
| Python environment and packages       | uv (MIT/Apache 2.0)                           | Poetry                           | pip + venv                 | One fast tool for Python versions, dependencies and the lockfile                                                          |
| Web API framework                     | FastAPI (MIT)                                 | Django REST Framework (BSD)      | Flask (BSD)                | Built-in validation and auto-generated API docs; quick to learn                                                           |
| Data validation                       | Pydantic (MIT)                                | attrs                            | marshmallow                | Comes with FastAPI; typed models catch bad input                                                                          |
| Database                              | SQLite (public domain)                        | PostgreSQL (open source)         | Supabase or Neon free tier | No setup to start; move to Postgres before deploying                                                                      |
| Database access and migrations        | SQLAlchemy 2 + Alembic (MIT)                  | SQLModel (MIT)                   | Peewee                     | Most widely used; Alembic tracks every schema change                                                                      |
| Money and locale formatting (backend) | `decimal` (standard library) + Babel (BSD)    | py-moneyed                       | —                          | Exact arithmetic; Babel knows ₹ lakh grouping and S$ formats                                                              |
| Frontend                              | React + TypeScript + Vite (MIT)               | SvelteKit                        | Vue                        | Largest community; TypeScript catches errors before runtime                                                               |
| UI components and styling             | Tailwind CSS + shadcn/ui (MIT)                | Mantine                          | MUI                        | Accessible components that you own as code                                                                                |
| Money formatting (display)            | Babel in the backend (ADR-0006)               | `Intl.NumberFormat` (browsers)   | Dinero.js (MIT)            | Money rules stay in one place; the API sends `amount.display` and the frontend shows it                                   |
| Charts                                | Recharts (MIT)                                | Apache ECharts (Apache 2.0)      | Chart.js (MIT)             | Simple React API; enough for v1                                                                                           |
| Dummy data                            | Own generator + one `random.Random(seed)`     | Faker (MIT)                      | Mimesis                    | Hand-written names and places are enough for 3 users; no extra dependency; the seed makes runs identical                  |
| Exchange rates                        | Frankfurter                                   | ExchangeRate-API open access     | fawazahmed0 currency-api   | Open source, no key, ECB source; see the spike results above                                                              |
| AI model                              | Claude API                                    | Ollama (local, free)             | Other hosted models        | Reliable tool use for an agent that must stick to real data                                                               |
| Agent framework                       | None: the provider SDK with a plain tool loop | Claude Agent SDK                 | LangGraph (MIT)            | Learn the basics first; add a framework only when we hit a real need                                                      |
| Backend tests                         | pytest + Hypothesis                           | unittest                         | —                          | Hypothesis generates edge cases for money arithmetic                                                                      |
| Frontend tests                        | Vitest + Testing Library (MIT)                | Jest                             | —                          | Shares Vite's configuration                                                                                               |
| End-to-end tests                      | Playwright (Apache 2.0)                       | Cypress                          | —                          | Free, tests several browsers                                                                                              |
| Lint and format                       | Ruff (Python); ESLint + Prettier (TypeScript) | Black + Flake8                   | —                          | Ruff replaces several tools and is very fast                                                                              |
| Type checking                         | Pyright; TypeScript strict mode               | mypy                             | —                          | Catches mixed-up types, such as a bare number where `Money` belongs                                                       |
| Commit hooks and secret scanning      | pre-commit + gitleaks (MIT)                   | detect-secrets                   | —                          | Stops API keys from reaching git                                                                                          |
| Dependency security                   | Dependabot + pip-audit and npm audit          | Renovate                         | —                          | Free alerts for packages with known vulnerabilities                                                                       |
| Continuous integration (CI)           | GitHub Actions                                | GitLab CI                        | —                          | Free for public repos; private repos get a monthly allowance                                                              |
| API testing by hand                   | FastAPI's built-in `/docs` page + Bruno (MIT) | Postman (free tier)              | HTTPie                     | Bruno saves requests as files in git                                                                                      |
| Containers                            | Docker Desktop (free for personal use)        | OrbStack (free for personal use) | Podman (Apache 2.0)        | Most tutorials assume Docker. Not installed yet; needed at milestone 6 (ship)                                             |
| Hosting: backend                      | Render free tier (sleeps when idle)           | Railway                          | Fly.io (paid by usage)     | Deploys on git push; free to start                                                                                        |
| Hosting: frontend                     | Cloudflare Pages                              | Vercel Hobby                     | Netlify                    | Generous free tier; static hosting                                                                                        |
| Error tracking                        | Sentry free plan                              | GlitchTip (open source)          | —                          | Shows the exact line where an error happened                                                                              |
| Task tracking                         | GitHub Issues + Projects                      | Linear free tier                 | Trello                     | Tasks live next to the code and pull requests                                                                             |

Free-tier limits change often, so each one is checked again when we reach that milestone.

## Milestones and release plan

![Release plan: 7 milestones, each with an exit gate](./roadmap.png)

A milestone closes only when its exit gate is met. Each milestone gets a target date at the previous milestone's wrap-up, based on actual pace.

| Milestone | Status | Dates |
| --- | --- | --- |
| M0 · Define | Done | Dec 1–4, 2026 (PRD approved at the M1 wrap-up) |
| M1 · Set up the project | Done | Dec 2–4, 2026 (estimated 1 week, took 3 days) |
| M2 · First vertical slice | Done | Dec 4–19, 2026 (target Dec 11; 5 working days, see `docs/retros/M2.md`) |
| M3 · Widget and dashboard | In progress | Target Jan 20, 2027 (steps in `docs/plans/M3.md`) |
| M4 · Multi-currency | Planned | — |
| M5 · AI assistant v1 | Planned | — |
| M6 · Ship | Planned | — |

## Risks, assumptions and decisions

The biggest risk is incorrect money arithmetic, so it is tested before any AI work begins.

**Assumptions**

- INR and SGD both use 2 decimal places. The design still reads the number of decimals from currency data, because some currencies (for example JPY) use none.
- Daily exchange rates are precise enough for spending analysis; live rates are not needed.
- Demo users replace real sign-in until a later release.

**Risks**

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Rounding errors in money arithmetic | Wrong totals; users stop trusting the app | Whole minor units, a `Money` type, property-based tests |
| AI assistant states numbers that aren't in the data | Users act on false information | Read-only tools that return real data; answers cite their source; an evaluation set run on every change |
| AI costs higher than expected | Unexpected bill | Monthly spending cap; a local Ollama model for routine testing; cached answers |
| Exchange-rate API outage or limit change | Converted totals missing | Cache the last rate with its date; switch to the fallback provider through `FxRateProvider` |
| Scope creep | The project never ships | Non-goals list, MoSCoW priorities, one thin slice at a time |
| Free-tier terms change | Hosting stops working | Docker keeps the app portable between hosts |
| Learning curve | Slow progress, lost motivation | Short spikes with a time limit; each milestone ends in something you can run |

**Decisions (open questions resolved Dec 4, 2026)**

| Question | Decision | Effect |
| --- | --- | --- |
| Which Singapore method is “PayWay”? | NETS | `payway` replaced by `nets` (method type: card) in the PRD and `config/countries.yaml` |
| Widget type | A card on a web dashboard | Confirmed by the M1 build; no mobile or extension work in v1 |
| “Wherever a transaction is done” | Both: track every transaction and store its location | Location stored from M2; the map stays FR-11 (Could) |
| Home currency | The user picks it at setup; no default | Demo users are seeded with an explicit home currency |
| Incoming money | Track both; focus the v1 UI on spending | Data model and dummy data include credits (salary, refunds) |
| Cash entry | FR-07 becomes a Must | Seven Must stories in the MVP |

## Glossary

| Term | Meaning |
| --- | --- |
| Account Aggregator (AA) | India's consent-based framework for sharing financial data between institutions, regulated by RBI |
| ADR | Architecture Decision Record: a short note recording a technical decision, the options considered and why |
| CI | Continuous integration: automated checks (lint, tests) that run on every push |
| Eval set | A fixed list of questions with known answers, used to measure the AI assistant |
| ISO 4217 | The standard three-letter currency codes, such as INR and SGD |
| Minor unit | The smallest unit of a currency: paisa for INR, cent for SGD |
| MoSCoW | A way to prioritise: Must, Should, Could, Won't |
| NETS | Singapore's local electronic payment network, used through NETS cards and NETS QR |
| p95 | The 95th percentile: 95% of requests are at least this fast |
| PAN | Primary Account Number: the full card number, which we never store |
| PayNow | Singapore's real-time bank transfer service, which uses a phone number, NRIC/FIN or UEN as the address |
| PCI DSS | The security standard for systems that handle card data |
| Seed | A starting number for random generation; the same seed always gives the same data |
| Spike | A short, time-limited experiment to answer one technical question |
| UEN | Unique Entity Number: a Singapore business registration number |
| UPI | Unified Payments Interface: India's real-time bank transfer system, addressed by a UPI ID (also called a VPA) |
| Vertical slice | One small feature built through every layer (data, API, UI) before the next feature starts |

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.6 | Dec 28, 2026 | Defined what counts as spending in summaries |
| 0.5 | Dec 28, 2026 | Date filters use the local day where the payment happened. Categories and country labels added to the country config |
| 0.4 | Dec 27, 2026 | M3 target moved from Jan 15 to Jan 20, 2027, because its first step finished 5 days late. Example API response updated: payment method label and time zone |
| 0.3 | Dec 19, 2026 | M2 marked done; M3 target date set. Tools updated to match what was built: the backend formats money for display (ADR-0006), and dummy data uses our own seeded generator instead of Faker |
| 0.2 | Dec 4, 2026 | Approved. Open questions resolved (NETS, home currency, incoming money, location, cash entry as Must). M0 and M1 marked done; M2 target date set. Repo copy made the source of truth |
| 0.1 | Dec 1, 2026 | First draft |

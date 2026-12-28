# Payment Monitor

![CI](https://github.com/joshishardul19/payment-monitor/actions/workflows/ci.yml/badge.svg)

A web app that shows a user's transactions across currencies and payment
methods in one place, with an AI assistant that explains their spending.
Version 1 covers India (INR: cash, card, UPI) and Singapore (SGD: PayNow,
card, cash, Apple Pay, PayPal).

## Status

Early development. Milestone **M1 (project setup)** is complete: the backend
and frontend run, and CI checks every pull request. The app uses **dummy data
only** and has no real bank or payment connections. See the
[PRD](docs/PRD.md) for the full plan.

## Prerequisites

Install these before cloning:

| Tool | Version | Install (macOS) | Check |
| --- | --- | --- | --- |
| Git | any recent | included with Xcode Command Line Tools | `git --version` |
| [uv](https://docs.astral.sh/uv/) | latest | `brew install uv` | `uv --version` |
| [Node.js](https://nodejs.org/) | 26 (see `frontend/.nvmrc`) | `brew install node` | `node --version` |

You do **not** need to install Python yourself. uv downloads the version the
backend needs (3.14, see `backend/.python-version`) on first use.

## Setup

Run these once, after cloning.

```bash
# 1. Get the code
git clone https://github.com/joshishardul19/payment-monitor.git
cd payment-monitor

# 2. Create your local environment file (never committed)
cp .env.example .env

# 3. Install backend dependencies (creates backend/.venv) and create the
#    database (backend/payment_monitor.db) with all migrations applied
cd backend
uv sync
uv run alembic upgrade head
uv run payment-monitor seed --seed 42   # fill it with demo data (replaces ALL data)
cd ..

# 4. Install frontend dependencies (creates frontend/node_modules)
cd frontend
npm ci
cd ..

# 5. Turn on the checks that run before every commit
uvx pre-commit install
```

Step 5 should print `pre-commit installed at .git/hooks/pre-commit`.

## Run the app

Use two terminals, one for each part. Both reload automatically when you
save a file. Stop either one with `Ctrl+C`.

**Terminal 1: backend API**

```bash
cd backend
uv run fastapi dev src/payment_monitor/main.py
```

Open <http://127.0.0.1:8000/docs>. You should see the interactive API docs:
`GET /health`, `GET /api/users`, `GET /api/options` and, for one user:

- `GET /api/users/{user_id}/transactions`, with filters, for example
  `?status=failed&status=pending&date_from=2026-10-22`
- `GET /api/users/{user_id}/summary`, spending for a day, week or month, for
  example `?period=month&date=2026-10-15`

**Terminal 2: frontend**

```bash
cd frontend
npm run dev
```

Open <http://localhost:5173>. You should see a user dropdown, a **Recent
transactions** card with 10 rows, a **Spending** card for a day, week or month,
and an **All transactions** table with filters. Pick **Ravi**, then the country
**India**, to see his ₹ rows (his trip). All your choices are kept in the page's
URL, so you can refresh, bookmark or share a view.
Vite forwards every `/api/...` request to the backend, so keep Terminal 1
running. If it isn't, the page shows "Is the backend running?".

## Test and check

These are the same checks CI runs on every pull request. Run them before you
push to avoid a red build.

**All of them at once** (from the repo root):

```bash
./scripts/check.sh
```

It runs every check below, prints a summary, and exits with an error if any
check failed. To run one check on its own:

**Backend** (from `backend/`):

```bash
uv run ruff check          # lint
uv run ruff format --check # formatting
uv run pyright             # type check
uv run pytest              # tests
```

**Frontend** (from `frontend/`):

```bash
npm run api:check          # generated API types match openapi.json
npm run lint
npm run format:check
npm test
npm run build
```

**Everything the pre-commit hooks check** (from the repo root):

```bash
uvx pre-commit run --all-files
```

To fix formatting automatically, run `uv run ruff format` in `backend/` or
`npm run format` in `frontend/`.

### After changing the API

The frontend's API types are generated from the backend. If you change a
shape or URL in `schemas.py` or `api.py`, run this from the repo root:

```bash
./scripts/generate-api.sh
```

It updates `openapi.json` and `frontend/src/api-schema.ts`. Commit both, and
don't edit them by hand. The checks fail if either one is out of date.

## Project layout

```
payment-monitor/
├── backend/      Python API (FastAPI): src/payment_monitor/, tests/
├── frontend/     React + TypeScript web app (Vite): src/
├── config/       Shared data files, e.g. countries.yaml
├── scripts/      check.sh (all checks), generate-api.sh (API types)
├── openapi.json  The API contract (generated, don't edit)
├── docs/         PRD, architecture, Architecture Decision Records (ADRs)
├── .github/      CI workflow and Dependabot config
├── .env.example  Environment variables the app needs (copy to .env)
└── .pre-commit-config.yaml   Checks that run on every commit
```

Country, currency, payment-method and category rules live in
`config/countries.yaml`, never in code. See [ADR-0002](docs/adr/0002-monorepo-layout.md).

## How we work

- Never commit directly to `main`. Every change goes through a branch and a
  pull request.
- Branch names: `type/short-description`, for example `feat/transactions-endpoint`,
  `fix/sgd-rounding`, `docs/readme`, `chore/ci`.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/):
  `feat: …`, `fix: …`, `docs: …`, `test: …`, `chore: …`.
- A pull request is merged only when CI is green. Review your own diff before
  merging.
- Significant technical decisions get an ADR in `docs/adr/`.
- Never commit secrets. Real values go in `.env`, which is git-ignored.

## Documentation

- [Product requirements (PRD)](docs/PRD.md): goals, scope, requirements and milestones
- [Architecture overview](docs/architecture.md): how the parts fit together
- [Architecture Decision Records](docs/adr/README.md): why things are built the way they are

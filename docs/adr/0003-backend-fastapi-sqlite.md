# ADR-0003: Build the backend with Python, FastAPI and SQLite

- Status: Proposed
- Date: 2026-12-02

## Context

The backend serves transactions, summaries and currency conversions over
HTTP, and later gives the AI agent its data tools. We need a language, a
web framework and a database. The tools should be free, well documented
and suitable for someone learning to build an app end to end.

## Options considered

**Language**

1. **Python.** Readable, and the main language for AI and data work.
2. TypeScript (Node.js). One language across frontend and backend, but a
   weaker ecosystem for data analysis and agents.
3. Go. Fast and simple to deploy, but a steeper start and fewer AI libraries.

**Web framework**

1. **FastAPI.** Validates input through type hints (Pydantic) and generates
   interactive API docs at `/docs` automatically.
2. Django REST Framework. Very complete, but large; much of it (admin,
   templates) is not needed here.
3. Flask. Small and simple, but validation and API docs must be added by hand.

**Database**

1. **SQLite.** A single file, no server to install, included with Python.
2. PostgreSQL. The production standard, but needs a server from day one.
3. A hosted free tier (Supabase, Neon). No local setup, but needs internet
   and an account, and free-tier terms can change.

## Decision

- **Python 3.14**, managed with **uv** and pinned per project. The
  machine's Python 3.15 is very new, and some libraries may not support it yet.
- **FastAPI** with **Pydantic** models for every request and response.
- **SQLite** for development, accessed through **SQLAlchemy 2**, with
  schema changes managed by **Alembic** migrations.
- We will move to **PostgreSQL** before deploying (milestone M6). Because
  all database access goes through SQLAlchemy, this should need
  configuration changes, not code rewrites.

## Consequences

- Getting started needs only `uv sync`; there is no database server to run.
- The `/docs` page lets us try every endpoint in a browser while building.
- SQLite allows only one writer at a time. That is fine for a demo, and is
  a reason to move to PostgreSQL before real use.
- We must not use SQLite-only SQL features, or the move to PostgreSQL gets
  harder. CI may later run tests against PostgreSQL to catch this.

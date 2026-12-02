# ADR-0002: Keep the whole project in one repository (monorepo)

- Status: Proposed
- Date: 2026-12-02

## Context

The app has a Python backend, a TypeScript frontend, shared configuration
(countries, currencies, payment methods) and, from milestone M5, an AI
agent. We need to decide whether these live in one Git repository or
several.

## Options considered

1. **One repository per part** (backend repo, frontend repo). Clear
   boundaries, but a feature that touches both needs two pull requests that
   must be merged together, and shared config has to be copied.
2. **One repository with a folder per part (monorepo).** One pull request
   per feature, one CI pipeline, one place for docs.

## Decision

We use a monorepo (option 2) with this layout:

```
payment-monitor/
├── backend/      Python API (FastAPI). Agent code is added here or in agent/ at M5
├── frontend/     React + TypeScript web app
├── config/       Data files shared by all parts, e.g. countries.yaml
├── docs/         PRD, ADRs, architecture, spike notes
└── .github/      CI workflows and Dependabot config
```

Rules:

- Folders are created only when they are first needed. We do not add empty
  folders for future work.
- Country, currency and payment-method rules live in `config/`, never as
  `if country == ...` in code (see the PRD, "Adding a country").
- Each part has its own dependency file (`backend/pyproject.toml`,
  `frontend/package.json`) and can be run on its own.

## Consequences

- A feature such as "show transactions" is one branch and one pull request
  across backend and frontend.
- CI must run checks for both parts; we use two parallel jobs.
- If the project grows into several teams, we may need to split it later.
  That would be recorded in a new ADR.

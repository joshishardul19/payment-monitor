# ADR-0001: Record architecture decisions

- Status: Proposed
- Date: 2026-12-02

## Context

This project will make many technical decisions (frameworks, data formats,
folder layout). The reasons behind them are easy to forget, and code alone
shows *what* was chosen, not *why*. Without a record, a later change can
undo a decision without knowing the problem it solved.

## Options considered

1. **No written record.** Rely on memory and commit messages. Fast, but
   reasons get lost and commit messages are hard to find later.
2. **One long design document.** Everything in one place, but it goes stale
   and nobody knows which parts are still true.
3. **Architecture Decision Records (ADRs).** One short Markdown file per
   decision, numbered, stored in the repo next to the code.

## Decision

We use ADRs (option 3), stored in `docs/adr/` and named
`NNNN-short-title.md`. Each ADR has the sections Context, Options
considered, Decision and Consequences.

- A new ADR starts as **Proposed** and becomes **Accepted** when its pull
  request is merged.
- An accepted ADR is not rewritten. If a decision changes, a new ADR
  replaces it, and the old one's status becomes **Superseded by ADR-NNNN**.
- We write an ADR when a decision is hard to reverse, affects several parts
  of the code, or would surprise a new developer.

## Consequences

- Anyone can read why the project is built the way it is.
- Changing a big decision means writing a new ADR, which forces us to think
  it through.
- Writing ADRs takes a little time, roughly 15 minutes each.

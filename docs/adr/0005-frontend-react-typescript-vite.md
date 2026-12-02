# ADR-0005: Build the frontend with React, TypeScript and Vite

- Status: Proposed
- Date: 2026-12-02

## Context

The frontend is a web dashboard whose main element is a
recent-transactions widget (PRD FR-01), with filters, summaries and later
charts and a map. It must format INR and SGD correctly, meet WCAG 2.2 AA,
and be quick to iterate on while learning.

## Options considered

**UI library**

1. **React.** The largest community, most tutorials and the most job demand.
2. SvelteKit. Less code and very fast, but a smaller ecosystem and fewer
   ready-made accessible components.
3. Vue. Gentle learning curve, but a smaller ecosystem than React.

**Language**

1. **TypeScript.** Catches type mistakes, such as passing a formatted
   string where a number is expected, before the code runs.
2. JavaScript. Less setup, but those mistakes only show up at runtime.

**Build tool**

1. **Vite.** Fast dev server, simple configuration, and an official
   React + TypeScript template.
2. Next.js. Adds server-side rendering and routing, which v1 doesn't need,
   and makes the setup harder to understand.

## Decision

- **React + TypeScript (strict mode) + Vite**, created from the official
  `react-ts` template.
- **Vitest** and **Testing Library** for tests, with **ESLint** and
  **Prettier** for linting and formatting.
- Money is formatted with the browser's built-in `Intl.NumberFormat`,
  using the locale from the country config (`en-IN`, `en-SG`). See ADR-0004.
- Styling (Tailwind CSS + shadcn/ui) and charts (Recharts) are added at
  milestone M3, when the first real UI is built, not during setup.

## Consequences

- Strict TypeScript produces more compile errors early, which is the point:
  each one is a bug caught before it reaches the browser.
- The frontend is a static site, so it can be hosted for free (for example
  on Cloudflare Pages).
- If we later need server-side rendering, we would move to a framework such
  as Next.js and record that in a new ADR.

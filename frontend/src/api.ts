// The API's URLs, and short names for its JSON shapes.
// The shapes come from api-schema.ts, which is generated from the backend.
// Never edit that file: run ./scripts/generate-api.sh from the repo root.
import type { components } from "./api-schema";

type Schemas = components["schemas"];

export type UserOut = Schemas["UserOut"];
// `amount.display` is text to show. For sorting or maths use `amount.minor`.
export type TransactionOut = Schemas["TransactionOut"];

// The "Recent transactions" widget (FR-01).
export const RECENT_LIMIT = 10;
// The "All transactions" table: the most the API gives at once. Ravi's India
// trip ended weeks before his newest transactions, so 10 would show only SGD.
export const TABLE_LIMIT = 100;

export const USERS_PATH = "/api/users";

export function transactionsPath(userId: number, limit: number): string {
  return `/api/users/${userId}/transactions?limit=${limit}`;
}

/**
 * GET a path and return its JSON.
 *
 * `as T` trusts the backend to send that shape. TypeScript can't check data
 * that arrives at runtime; the backend's tests guard the contract.
 */
export async function getJson<T>(
  path: string,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(path, { signal });
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  return (await response.json()) as T;
}

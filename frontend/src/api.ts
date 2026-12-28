// The API's URLs, and short names for its JSON shapes.
// The shapes come from api-schema.ts, which is generated from the backend.
// Never edit that file: run ./scripts/generate-api.sh from the repo root.
import type { components, operations } from "./api-schema";

type Schemas = components["schemas"];

export type UserOut = Schemas["UserOut"];
// `amount.display` is text to show. For sorting or maths use `amount.minor`.
export type TransactionOut = Schemas["TransactionOut"];
export type OptionsOut = Schemas["OptionsOut"];
// One choice in a dropdown.
export type Option = Schemas["OptionOut"];
export type SummaryOut = Schemas["SummaryOut"];
// Spending in one currency.
export type SpendingOut = Schemas["CurrencySpendingOut"];
export type Period = Schemas["Period"]; // "day", "week" or "month"

type TransactionQuery = NonNullable<
  operations["list_transactions_api_users__user_id__transactions_get"]["parameters"]["query"]
>;
// "country", "status", "date_from", …
export type FilterName = Exclude<keyof TransactionQuery, "limit">;
// One value per filter. "" means "don't filter".
export type Filters = Record<FilterName, string>;

// The "Recent transactions" widget (FR-01).
export const RECENT_LIMIT = 10;
// The "All transactions" table: the most the API gives at once. Ravi's India
// trip ended weeks before his newest transactions, so 10 would show only SGD.
export const TABLE_LIMIT = 100;

export const USERS_PATH = "/api/users";
export const OPTIONS_PATH = "/api/options";

export function transactionsPath(
  userId: number,
  limit: number,
  filters?: Filters,
): string {
  // URLSearchParams also escapes special characters, such as "&" in a value.
  const params = new URLSearchParams({ limit: String(limit) });
  for (const [name, value] of Object.entries(filters ?? {})) {
    if (value) {
      params.set(name, value);
    }
  }
  return `/api/users/${userId}/transactions?${params.toString()}`;
}

/** `date` is any day in the period; "" means the newest one with data. */
export function summaryPath(
  userId: number,
  period: string,
  date: string,
): string {
  const params = new URLSearchParams({ period });
  if (date) {
    params.set("date", date);
  }
  return `/api/users/${userId}/summary?${params.toString()}`;
}

/** The backend answered, but with an error such as 404 or 422. */
export class HttpError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`HTTP ${status}`);
    this.status = status;
  }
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
    throw new HttpError(response.status);
  }
  return (await response.json()) as T;
}

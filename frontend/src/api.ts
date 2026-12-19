// The API's JSON shapes and URLs: the frontend side of the contract.
// Keep in sync with backend/src/payment_monitor/schemas.py (same names).

export interface UserOut {
  id: number;
  name: string;
  home_country: string;
  home_currency: string;
}

export interface AmountOut {
  minor: number; // 25050, for sorting and totals. Never do maths on `display`.
  currency: string; // "INR"
  display: string; // "₹250.50", already formatted by the backend
}

export interface LocationOut {
  country: string;
  city: string;
}

export type Direction = "debit" | "credit";
export type Status = "success" | "pending" | "failed";

export interface TransactionOut {
  id: number;
  user_id: number;
  amount: AmountOut;
  direction: Direction;
  merchant_name: string;
  category: string;
  payment_method: string;
  status: Status;
  occurred_at: string; // UTC, "2026-10-25T03:15:00Z" (JSON has no date type)
  location: LocationOut;
}

// 100 (the API's maximum), not the default 10: Ravi's India trip ended weeks
// before his newest transactions, so 10 rows would show only SGD.
export const TRANSACTION_LIMIT = 100;

export const USERS_PATH = "/api/users";

export function transactionsPath(userId: number): string {
  return `/api/users/${userId}/transactions?limit=${TRANSACTION_LIMIT}`;
}

/**
 * GET a path and return its JSON.
 *
 * `as T` trusts the backend to send the shape above. TypeScript can't check
 * data that arrives at runtime; the backend's tests guard the contract.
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

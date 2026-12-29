// A fake backend and fake data, shared by the test files.
import { vi } from "vitest";
import type { OptionsOut, SummaryOut, TransactionOut, UserOut } from "../api";

export const USERS: UserOut[] = [
  { id: 1, name: "Asha", home_country: "IN", home_currency: "INR" },
  { id: 2, name: "Mei", home_country: "SG", home_currency: "SGD" },
  { id: 3, name: "Ravi", home_country: "SG", home_currency: "SGD" },
];

const OPTIONS: OptionsOut = {
  countries: [
    { key: "IN", label: "India" },
    { key: "SG", label: "Singapore" },
  ],
  currencies: [
    { key: "INR", label: "INR" },
    { key: "SGD", label: "SGD" },
  ],
  payment_methods: [
    { key: "upi", label: "UPI" },
    { key: "paynow", label: "PayNow" },
  ],
  categories: [
    { key: "food_and_drink", label: "Food & drink" },
    { key: "transport", label: "Transport" },
  ],
};

let nextId = 1;

/** A valid SGD transaction. Tests change only the fields they care about. */
export function transaction(
  userId: number,
  changes: Partial<TransactionOut> = {},
): TransactionOut {
  return {
    id: nextId++,
    user_id: userId,
    amount: { minor: 1200, currency: "SGD", display: "$12.00" },
    direction: "debit",
    merchant_name: "Kopi Corner",
    category: "food_and_drink",
    payment_method: { key: "paynow", label: "PayNow" },
    status: "success",
    occurred_at: "2026-11-30T03:15:00Z",
    location: {
      country: "SG",
      city: "Singapore",
      time_zone: "Asia/Singapore",
    },
    ...changes,
  };
}

export const CHAI_IN_BENGALURU: Partial<TransactionOut> = {
  merchant_name: "Chai Point",
  amount: { minor: 25050, currency: "INR", display: "₹250.50" },
  payment_method: { key: "upi", label: "UPI" },
  location: { country: "IN", city: "Bengaluru", time_zone: "Asia/Kolkata" },
};

/** A month of spending in two currencies. */
export const NOVEMBER: SummaryOut = {
  period: "month",
  date_from: "2026-11-01",
  date_to: "2026-11-30",
  spending: [
    {
      total: { minor: 100646, currency: "INR", display: "₹1,006.46" },
      by_category: [
        {
          key: "food_and_drink",
          label: "Food & drink",
          amount: { minor: 90000, currency: "INR", display: "₹900.00" },
        },
        {
          key: "transport",
          label: "Transport",
          amount: { minor: 10646, currency: "INR", display: "₹106.46" },
        },
      ],
      by_payment_method: [
        {
          key: "upi",
          label: "UPI",
          amount: { minor: 100646, currency: "INR", display: "₹1,006.46" },
        },
      ],
    },
    {
      total: { minor: 162976, currency: "SGD", display: "$1,629.76" },
      by_category: [
        {
          key: "groceries",
          label: "Groceries",
          amount: { minor: 162976, currency: "SGD", display: "$1,629.76" },
        },
      ],
      by_payment_method: [
        {
          key: "paynow",
          label: "PayNow",
          amount: { minor: 162976, currency: "SGD", display: "$1,629.76" },
        },
      ],
    },
  ],
};

const NO_SPENDING: SummaryOut = {
  period: "month",
  date_from: "2026-11-01",
  date_to: "2026-11-30",
  spending: [],
};

/**
 * What the backend answers for one user when the page has no filters: these
 * rows, newest first, and an empty spending summary. The widget asks for 10
 * rows and the table for 100, so each has its own URL.
 */
export function transactionRoutes(
  userId: number,
  rows: TransactionOut[],
): Record<string, unknown> {
  const path = `/api/users/${userId}/transactions`;
  return {
    [`${path}?limit=10`]: rows.slice(0, 10),
    [`${path}?limit=100`]: rows,
    [`/api/users/${userId}/summary?period=month`]: NO_SPENDING,
  };
}

/** Use this as a route's answer, and the request stays "loading" for ever. */
export const NEVER = Symbol("never answers");

/**
 * Replace the browser's fetch with a fake backend: each URL in `routes`
 * answers 200 with that JSON, and so does /api/options. Any other URL answers
 * with the `otherwise` status.
 */
export function fakeBackend(routes: Record<string, unknown>, otherwise = 404) {
  const answers: Record<string, unknown> = {
    "/api/options": OPTIONS,
    ...routes,
  };
  const fetchMock = vi.fn((url: string) => {
    if (answers[url] === NEVER) {
      return new Promise<Response>(() => {});
    }
    const known = url in answers;
    return Promise.resolve({
      ok: known,
      status: known ? 200 : otherwise,
      json: () => Promise.resolve(known ? answers[url] : { detail: "Error" }),
    } as Response);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

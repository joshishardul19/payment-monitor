import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { TransactionOut, UserOut } from "./api";
import App from "./App";

const USERS: UserOut[] = [
  { id: 1, name: "Asha", home_country: "IN", home_currency: "INR" },
  { id: 2, name: "Mei", home_country: "SG", home_currency: "SGD" },
  { id: 3, name: "Ravi", home_country: "SG", home_currency: "SGD" },
];

let nextId = 1;

/** A valid SGD transaction. Tests change only the fields they care about. */
function transaction(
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

const CHAI_IN_BENGALURU: Partial<TransactionOut> = {
  merchant_name: "Chai Point",
  amount: { minor: 25050, currency: "INR", display: "₹250.50" },
  payment_method: { key: "upi", label: "UPI" },
  location: { country: "IN", city: "Bengaluru", time_zone: "Asia/Kolkata" },
};

/**
 * What the backend answers for one user, newest first. The widget asks for 10
 * rows and the table for 100, so each has its own URL.
 */
function transactionRoutes(
  userId: number,
  rows: TransactionOut[],
): Record<string, unknown> {
  const path = `/api/users/${userId}/transactions`;
  return {
    [`${path}?limit=10`]: rows.slice(0, 10),
    [`${path}?limit=100`]: rows,
  };
}

/**
 * Replace the browser's fetch with a fake backend: each URL in `routes`
 * answers 200 with that JSON, any other URL answers 404.
 */
function fakeBackend(routes: Record<string, unknown>) {
  const fetchMock = vi.fn((url: string) => {
    const known = url in routes;
    return Promise.resolve({
      ok: known,
      status: known ? 200 : 404,
      json: () =>
        Promise.resolve(known ? routes[url] : { detail: "Not Found" }),
    } as Response);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

afterEach(() => {
  vi.unstubAllGlobals(); // give the next test the real fetch back
});

/** The "Recent transactions" card. */
function findWidget() {
  return screen.findByRole("region", { name: "Recent transactions" });
}

describe("App", () => {
  it("shows the heading, and says when there are no users", async () => {
    fakeBackend({ "/api/users": [] });
    render(<App />);

    expect(
      screen.getByRole("heading", { name: /payment monitor/i }),
    ).toBeInTheDocument();
    expect(await screen.findByText(/no users yet/i)).toBeInTheDocument();
  });

  it("shows an error when the backend doesn't answer", async () => {
    fakeBackend({}); // every URL is a 404
    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /could not load users/i,
    );
  });

  it("starts with the first user", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(1, [transaction(1, CHAI_IN_BENGALURU)]),
    });
    render(<App />);

    const widget = await findWidget();
    expect(await within(widget).findByText("Chai Point")).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: "User" })).toHaveValue("1");
  });

  it("shows Ravi's INR and SGD rows after switching to Ravi", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(1, []),
      ...transactionRoutes(3, [
        transaction(3),
        transaction(3, CHAI_IN_BENGALURU),
      ]),
    });
    render(<App />);

    fireEvent.change(await screen.findByRole("combobox", { name: "User" }), {
      target: { value: "3" },
    });

    const table = await screen.findByRole("table", { name: /ravi/i });
    expect(within(table).getByText("$12.00")).toBeInTheDocument();
    expect(within(table).getByText("₹250.50")).toBeInTheDocument();
    expect(within(table).getByText("Bengaluru, IN")).toBeInTheDocument();
  });
});

describe("Recent transactions (FR-01)", () => {
  it("shows 10 rows, while the table shows them all", async () => {
    const rows = Array.from({ length: 12 }, () => transaction(1));
    fakeBackend({ "/api/users": USERS, ...transactionRoutes(1, rows) });
    render(<App />);

    const widget = await findWidget();
    expect(await within(widget).findAllByRole("listitem")).toHaveLength(10);

    const table = await screen.findByRole("table");
    expect(within(table).getAllByRole("row")).toHaveLength(13); // 12 + header
  });

  it("shows each row in the local time of its own country", async () => {
    // The same moment, 03:15 UTC, in two countries.
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(1, [
        transaction(1),
        transaction(1, CHAI_IN_BENGALURU),
      ]),
    });
    render(<App />);

    const widget = await findWidget();
    const [singapore, india] = await within(widget).findAllByRole("listitem");
    expect(singapore).toHaveTextContent(/\b11:15\b.*Singapore/);
    expect(india).toHaveTextContent(/\b0?8:45\b.*Bengaluru/);
  });

  it("shows the amount with its currency, method label and status", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(1, [
        transaction(1, {
          payment_method: { key: "apple_pay", label: "Apple Pay" },
        }),
      ]),
    });
    render(<App />);

    const row = await within(await findWidget()).findByRole("listitem");
    expect(row).toHaveTextContent("$12.00 SGD");
    expect(row).toHaveTextContent("Apple Pay");
    expect(row).not.toHaveTextContent("apple_pay");
    expect(row).toHaveTextContent("Success");
  });

  it("marks money coming in with +", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(1, [
        transaction(1, {
          direction: "credit",
          amount: { minor: 300000, currency: "SGD", display: "$3,000.00" },
        }),
      ]),
    });
    render(<App />);

    const widget = await findWidget();
    expect(await within(widget).findByText("+$3,000.00")).toBeInTheDocument();
  });

  it("writes failed and pending as words, not only colours", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(1, [
        transaction(1, { status: "failed" }),
        transaction(1, { status: "pending" }),
      ]),
    });
    render(<App />);

    const widget = await findWidget();
    expect(await within(widget).findByText("Failed")).toBeInTheDocument();
    expect(within(widget).getByText("Pending")).toBeInTheDocument();
  });
});

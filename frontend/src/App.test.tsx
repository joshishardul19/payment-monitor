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

function transactionsUrl(userId: number): string {
  return `/api/users/${userId}/transactions?limit=100`;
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

describe("App", () => {
  it("shows the heading, and says when there are no users", async () => {
    fakeBackend({ "/api/users": [] });
    render(<App />);

    expect(
      screen.getByRole("heading", { name: /payment monitor/i }),
    ).toBeInTheDocument();
    expect(await screen.findByText(/no users yet/i)).toBeInTheDocument();
  });

  it("starts with the first user's transactions", async () => {
    fakeBackend({
      "/api/users": USERS,
      [transactionsUrl(1)]: [transaction(1, CHAI_IN_BENGALURU)],
    });
    render(<App />);

    expect(await screen.findByText("Chai Point")).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: "User" })).toHaveValue("1");
  });

  it("asks for 100 transactions, so Ravi's India trip is included", async () => {
    const fetchMock = fakeBackend({
      "/api/users": USERS,
      [transactionsUrl(1)]: [],
    });
    render(<App />);

    await screen.findByText(/no transactions yet/i);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/users/1/transactions?limit=100",
      expect.anything(),
    );
  });

  it("shows Ravi's INR and SGD rows (the M2 exit gate)", async () => {
    fakeBackend({
      "/api/users": USERS,
      [transactionsUrl(1)]: [],
      [transactionsUrl(3)]: [transaction(3), transaction(3, CHAI_IN_BENGALURU)],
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

  it("marks money coming in with + and shows failed payments", async () => {
    fakeBackend({
      "/api/users": USERS,
      [transactionsUrl(1)]: [
        transaction(1, {
          direction: "credit",
          merchant_name: "Salary",
          amount: { minor: 300000, currency: "SGD", display: "$3,000.00" },
        }),
        transaction(1, { status: "failed" }),
      ],
    });
    render(<App />);

    expect(await screen.findByText("+$3,000.00")).toBeInTheDocument();
    expect(screen.getByText("failed")).toBeInTheDocument();
  });

  it("shows the payment method's label, not its key", async () => {
    fakeBackend({
      "/api/users": USERS,
      [transactionsUrl(1)]: [
        transaction(1, {
          payment_method: { key: "apple_pay", label: "Apple Pay" },
        }),
      ],
    });
    render(<App />);

    expect(await screen.findByText("Apple Pay")).toBeInTheDocument();
    expect(screen.queryByText("apple_pay")).not.toBeInTheDocument();
  });

  it("shows an error when the backend doesn't answer", async () => {
    fakeBackend({}); // every URL is a 404
    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /could not load users/i,
    );
  });
});

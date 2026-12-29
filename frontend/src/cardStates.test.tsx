import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";
import {
  fakeBackend,
  NEVER,
  NOVEMBER,
  transaction,
  transactionRoutes,
  USERS,
} from "./test/fakes";

const CARDS = [
  {
    title: "Recent transactions",
    url: "/api/users/1/transactions?limit=10",
    loading: "Loading transactions…",
    empty: "No transactions yet.",
  },
  {
    title: "Spending",
    url: "/api/users/1/summary?period=month",
    loading: "Loading spending…",
    empty: "No spending in this period.",
  },
  {
    title: "All transactions",
    url: "/api/users/1/transactions?limit=100",
    loading: "Loading transactions…",
    empty: "No transactions yet.",
  },
];

/** Asha has no data yet, so every card is empty. */
const EMPTY_ROUTES = { "/api/users": USERS, ...transactionRoutes(1, []) };

async function findCard(title: string) {
  return within(await screen.findByRole("region", { name: title }));
}

describe.each(CARDS)("$title", ({ title, url, loading, empty }) => {
  it("says that it is loading", async () => {
    fakeBackend({ ...EMPTY_ROUTES, [url]: NEVER });
    render(<App />);

    const card = await findCard(title);
    expect(card.getByRole("status")).toHaveTextContent(loading);
  });

  it("says when there is nothing to show", async () => {
    fakeBackend(EMPTY_ROUTES);
    render(<App />);

    const card = await findCard(title);
    expect(await card.findByText(empty)).toBeInTheDocument();
  });

  it("shows an error, and can try again", async () => {
    // Everything works, except this card's own URL.
    const others = Object.entries(EMPTY_ROUTES).filter(([key]) => key !== url);
    fakeBackend(Object.fromEntries(others), 500);
    render(<App />);
    const card = await findCard(title);
    expect(await card.findByRole("alert")).toHaveTextContent(/could not load/i);
    expect(screen.getAllByRole("alert")).toHaveLength(1); // only this card

    fakeBackend(EMPTY_ROUTES); // the backend is fixed
    fireEvent.click(card.getByRole("button", { name: /^try again/i }));

    expect(await card.findByText(empty)).toBeInTheDocument();
    expect(card.queryByRole("alert")).not.toBeInTheDocument();
  });
});

describe("While new data loads", () => {
  const ASHA_ROUTES = {
    "/api/users": USERS,
    ...transactionRoutes(1, [transaction(1)]),
    "/api/users/1/summary?period=month": NOVEMBER,
  };

  it("keeps the old rows when a filter changes", async () => {
    fakeBackend({
      ...ASHA_ROUTES,
      "/api/users/1/transactions?limit=100&status=failed": NEVER,
    });
    render(<App />);
    const card = await findCard("All transactions");
    await card.findByText("Kopi Corner");

    fireEvent.change(card.getByLabelText("Status"), {
      target: { value: "failed" },
    });

    expect(card.getByText("Kopi Corner")).toBeInTheDocument();
    expect(card.getByRole("status")).toHaveTextContent("Updating…");
  });

  it("keeps the old amounts when the period changes", async () => {
    fakeBackend({ ...ASHA_ROUTES, "/api/users/1/summary?period=week": NEVER });
    render(<App />);
    const card = await findCard("Spending");
    await card.findByText("Groceries");

    fireEvent.click(card.getByRole("radio", { name: "Week" }));

    expect(card.getByText("Groceries")).toBeInTheDocument();
  });

  it("removes the old data at once when the user changes", async () => {
    fakeBackend({
      ...ASHA_ROUTES,
      "/api/users/3/transactions?limit=10": NEVER,
      "/api/users/3/transactions?limit=100": NEVER,
      "/api/users/3/summary?period=month": NEVER,
    });
    render(<App />);
    await screen.findByText("Groceries");
    await waitFor(() => {
      expect(screen.getAllByText("Kopi Corner")).toHaveLength(2);
    });

    fireEvent.change(screen.getByLabelText("User"), { target: { value: "3" } });

    // Asha's data must never appear under Ravi's name, not even briefly.
    expect(screen.queryByText("Kopi Corner")).not.toBeInTheDocument();
    expect(screen.queryByText("Groceries")).not.toBeInTheDocument();
  });
});

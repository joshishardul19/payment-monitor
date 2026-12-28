import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";
import {
  CHAI_IN_BENGALURU,
  fakeBackend,
  transaction,
  transactionRoutes,
  USERS,
} from "./test/fakes";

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
    fakeBackend({}); // /api/users is a 404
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

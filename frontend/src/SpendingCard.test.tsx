import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { SummaryOut } from "./api";
import App from "./App";
import {
  fakeBackend,
  transaction,
  transactionRoutes,
  USERS,
} from "./test/fakes";

const URL_FOR_ASHA = "/api/users/1/summary";

const NOVEMBER: SummaryOut = {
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

function empty(date_from: string, date_to: string): SummaryOut {
  return { period: "month", date_from, date_to, spending: [] };
}
const OCTOBER = empty("2026-10-01", "2026-10-31");

/** A fake backend with Asha's transactions and these summaries. */
function fakeSummaries(summaries: Record<string, SummaryOut>, otherwise = 404) {
  const routes = Object.fromEntries(
    Object.entries(summaries).map(([query, summary]) => [
      `${URL_FOR_ASHA}?${query}`,
      summary,
    ]),
  );
  return fakeBackend(
    {
      "/api/users": USERS,
      ...transactionRoutes(1, [transaction(1)]),
      ...routes,
    },
    otherwise,
  );
}

/** Open the page with this URL, like following a link. */
function openPage(search = "") {
  window.history.replaceState(null, "", `/${search}`);
  render(<App />);
}

async function findCard() {
  return within(await screen.findByRole("region", { name: "Spending" }));
}

type Card = Awaited<ReturnType<typeof findCard>>;

function press(card: Card, name: string) {
  fireEvent.click(card.getByRole("button", { name }));
}

function pick(card: Card, name: string) {
  fireEvent.click(card.getByRole("radio", { name }));
}

describe("Spending card (FR-04)", () => {
  it("shows one table per currency, as the backend sent it", async () => {
    fakeSummaries({ "period=month": NOVEMBER });
    openPage();
    const card = await findCard();

    const rupees = await card.findByRole("table", { name: "Spending in INR" });
    const rows = within(rupees)
      .getAllByRole("row")
      .map((row) => row.textContent);
    expect(rows).toEqual([
      "CategorySpent",
      "Food & drink₹900.00",
      "Transport₹106.46",
      "Total₹1,006.46",
    ]);
    expect(
      card.getByRole("table", { name: "Spending in SGD" }),
    ).toHaveTextContent("Total$1,629.76");
  });

  it("switches to payment methods without asking the backend again", async () => {
    const fetchMock = fakeSummaries({ "period=month": NOVEMBER });
    openPage();
    const card = await findCard();
    await card.findByText("Food & drink");
    const requestsBefore = fetchMock.mock.calls.length;

    pick(card, "Payment method");

    expect(card.getByText("UPI")).toBeInTheDocument();
    expect(card.queryByText("Food & drink")).not.toBeInTheDocument();
    expect(window.location.search).toBe("?summary_by=payment_method");
    expect(fetchMock.mock.calls).toHaveLength(requestsBefore);
  });

  it("changes the period", async () => {
    fakeSummaries({
      "period=month": NOVEMBER,
      "period=week": empty("2026-11-23", "2026-11-29"),
    });
    openPage();
    const card = await findCard();
    await card.findByText("Food & drink");

    pick(card, "Week");

    expect(window.location.search).toBe("?period=week");
    expect(await card.findByText(/no spending/i)).toBeInTheDocument();
    expect(card.getByRole("radio", { name: "Week" })).toBeChecked();
  });

  it("moves to the previous and next period, and back to the latest", async () => {
    fakeSummaries({
      "period=month": NOVEMBER,
      "period=month&date=2026-10-31": OCTOBER,
      "period=month&date=2026-11-01": NOVEMBER,
    });
    openPage();
    const card = await findCard();
    await card.findByText("Food & drink");

    press(card, "Previous");
    expect(window.location.search).toBe("?summary_date=2026-10-31");
    await card.findByText(/no spending/i);

    press(card, "Next");
    expect(window.location.search).toBe("?summary_date=2026-11-01");
    await card.findByText("Food & drink");

    press(card, "Latest");
    expect(window.location.search).toBe("");
    expect(await card.findByText("Food & drink")).toBeInTheDocument();
  });

  it("opens a link with its choices filled in", async () => {
    fakeSummaries({ "period=week&date=2026-11-10": NOVEMBER });
    openPage("?period=week&summary_date=2026-11-10&summary_by=payment_method");
    const card = await findCard();

    expect(await card.findByText("UPI")).toBeInTheDocument();
    expect(card.getByRole("radio", { name: "Week" })).toBeChecked();
    expect(card.getByRole("radio", { name: "Payment method" })).toBeChecked();
  });

  it("says when there was no spending, and still shows the dates", async () => {
    fakeSummaries({ "period=month": OCTOBER });
    openPage();
    const card = await findCard();

    expect(await card.findByText(/no spending/i)).toBeInTheDocument();
    expect(card.getByText(/2026/)).toBeInTheDocument();
    expect(card.queryByRole("table")).not.toBeInTheDocument();
  });

  it("explains a link that isn't valid, and Latest repairs it", async () => {
    // Any URL the fake backend doesn't know is a 422 here.
    fakeSummaries({ "period=month": NOVEMBER }, 422);
    openPage("?period=year&summary_date=2026-11-10");
    const card = await findCard();

    const alert = await card.findByRole("alert");
    expect(alert).toHaveTextContent(/period or date that isn't valid/i);

    press(card, "Latest");

    expect(window.location.search).toBe("");
    expect(await card.findByText("Food & drink")).toBeInTheDocument();
  });
});

describe("The spending card and the table's filters", () => {
  it("don't affect each other", async () => {
    const fetchMock = fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(1, [transaction(1)]),
      [`${URL_FOR_ASHA}?period=month&date=2026-10-31`]: OCTOBER,
      "/api/users/1/transactions?limit=100&status=failed": [],
    });
    openPage("?summary_date=2026-10-31");
    const card = await findCard();
    await card.findByText(/no spending/i);

    fireEvent.change(screen.getByLabelText("Status"), {
      target: { value: "failed" },
    });
    await screen.findByText(/no transactions match/i);
    pick(card, "Payment method");
    fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));

    // Clearing the filters leaves the card's own choices alone.
    const params = new URLSearchParams(window.location.search);
    expect(params.get("status")).toBeNull();
    expect(params.get("summary_date")).toBe("2026-10-31");
    expect(params.get("summary_by")).toBe("payment_method");
    // The filter didn't make the card load again.
    const summaryRequests = fetchMock.mock.calls.filter(([url]) =>
      url.includes("/summary"),
    );
    expect(summaryRequests).toHaveLength(1);
  });
});

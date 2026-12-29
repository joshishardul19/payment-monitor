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
  CHAI_IN_BENGALURU,
  fakeBackend,
  transaction,
  transactionRoutes,
  USERS,
} from "./test/fakes";

/** Asha's API URL for the table, with these filters. */
function tableUrl(filters: string, userId = 1) {
  return `/api/users/${userId}/transactions?limit=100&${filters}`;
}

/** Open the page with this URL, like following a link. */
function openPage(search = "") {
  window.history.replaceState(null, "", `/${search}`);
  render(<App />);
}

/** The "All transactions" card, once it is on the page. */
async function findTableCard() {
  const card = await screen.findByRole("region", { name: "All transactions" });
  return within(card);
}

async function choose(label: string, value: string) {
  fireEvent.change(await screen.findByLabelText(label), { target: { value } });
}

const KOPI_AND_CHAI = transactionRoutes(1, [
  transaction(1),
  transaction(1, CHAI_IN_BENGALURU),
]);
const ONLY_CHAI = [transaction(1, CHAI_IN_BENGALURU)];

describe("Filter bar (FR-02)", () => {
  it("puts the filter in the URL and filters the table", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...KOPI_AND_CHAI,
      [tableUrl("country=IN")]: ONLY_CHAI,
    });
    openPage();
    const card = await findTableCard();
    expect(await card.findByText("Kopi Corner")).toBeInTheDocument();
    await card.findByRole("option", { name: "India" }); // the choices loaded

    await choose("Country", "IN");

    expect(window.location.search).toBe("?country=IN");
    // The old rows stay until the new ones arrive, so wait for them to go.
    await waitFor(() => {
      expect(card.queryByText("Kopi Corner")).not.toBeInTheDocument();
    });
    expect(card.getByText("Chai Point")).toBeInTheDocument();
  });

  it("does not change the Recent transactions widget", async () => {
    const fetchMock = fakeBackend({
      "/api/users": USERS,
      ...KOPI_AND_CHAI,
      [tableUrl("status=failed")]: [],
    });
    openPage();
    await choose("Status", "failed");
    await screen.findByText(/no transactions match/i);

    const widget = within(
      screen.getByRole("region", { name: "Recent transactions" }),
    );
    expect(await widget.findAllByRole("listitem")).toHaveLength(2);
    // It wasn't loaded again either.
    const widgetRequests = fetchMock.mock.calls.filter(
      ([url]) => url.includes("limit=10&") || url.endsWith("limit=10"),
    );
    expect(widgetRequests).toHaveLength(1);
  });

  it("opens a link with the user and the filters filled in", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(3, []),
      [tableUrl("country=IN&status=failed&date_from=2026-10-22", 3)]: [
        transaction(3, CHAI_IN_BENGALURU),
      ],
    });
    openPage("?user=3&country=IN&status=failed&date_from=2026-10-22");

    const card = await findTableCard();
    expect(await card.findByText("Chai Point")).toBeInTheDocument();
    expect(screen.getByLabelText("User")).toHaveValue("3");
    expect(screen.getByLabelText("Country")).toHaveValue("IN");
    expect(screen.getByLabelText("Status")).toHaveValue("failed");
    expect(screen.getByLabelText("From")).toHaveValue("2026-10-22");
    // Look inside this card: the Spending card has a "Category" choice too.
    expect(card.getByLabelText("Category")).toHaveValue("");
  });

  it("undoes the last filter with the Back button", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...KOPI_AND_CHAI,
      [tableUrl("country=IN")]: ONLY_CHAI,
    });
    openPage();
    const card = await findTableCard();
    await card.findByRole("option", { name: "India" });
    await choose("Country", "IN");
    await waitFor(() => {
      expect(card.queryByText("Kopi Corner")).not.toBeInTheDocument();
    });

    window.history.back();

    expect(await card.findByText("Kopi Corner")).toBeInTheDocument();
    expect(screen.getByLabelText("Country")).toHaveValue("");
  });

  it("keeps the filters when the user changes", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(1, []),
      ...transactionRoutes(3, []),
      [tableUrl("country=IN")]: [],
      [tableUrl("country=IN", 3)]: [transaction(3, CHAI_IN_BENGALURU)],
    });
    openPage("?country=IN");
    await choose("User", "3");

    const card = await findTableCard();
    expect(await card.findByText("Chai Point")).toBeInTheDocument();
    const params = new URLSearchParams(window.location.search);
    expect(params.get("user")).toBe("3");
    expect(params.get("country")).toBe("IN");
  });

  it("clears the filters but keeps the user", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(3, [transaction(3)]),
      [tableUrl("status=failed&date_to=2026-10-31", 3)]: [],
    });
    openPage("?user=3&status=failed&date_to=2026-10-31");
    const card = await findTableCard();
    await card.findByText(/no transactions match/i);

    fireEvent.click(card.getByRole("button", { name: "Clear filters" }));

    expect(window.location.search).toBe("?user=3");
    expect(await card.findByText("Kopi Corner")).toBeInTheDocument();
    expect(screen.getByLabelText("To")).toHaveValue("");
  });

  it("waits for a sensible year before it filters by date", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...KOPI_AND_CHAI,
      [tableUrl("date_from=2026-10-22")]: ONLY_CHAI,
    });
    openPage();

    await choose("From", "0202-10-22"); // halfway through typing 2026
    expect(window.location.search).toBe("");

    await choose("From", "2026-10-22");
    await waitFor(() => {
      expect(window.location.search).toBe("?date_from=2026-10-22");
    });
  });
});

describe("Messages above or instead of the table", () => {
  it("explains dates in the wrong order without asking the backend", async () => {
    const fetchMock = fakeBackend({ "/api/users": USERS, ...KOPI_AND_CHAI });
    openPage("?date_from=2026-10-31&date_to=2026-10-22");

    const card = await findTableCard();
    expect(card.getByRole("alert")).toHaveTextContent(
      /start date is after the end date/i,
    );
    const urls = fetchMock.mock.calls.map(([url]) => url);
    expect(urls.some((url) => url.includes("date_from"))).toBe(false);
  });

  it("explains a link with a filter that isn't valid", async () => {
    // Any URL the fake backend doesn't know is a 422 here.
    fakeBackend({ "/api/users": USERS, ...KOPI_AND_CHAI }, 422);
    openPage("?status=faild");

    const card = await findTableCard();
    const alert = await card.findByRole("alert");
    expect(alert).toHaveTextContent(/filter that isn't valid/i);
    expect(alert).not.toHaveTextContent(/backend/i);
    // The dropdown shows the wrong value, instead of pretending it's "Any".
    expect(screen.getByLabelText("Status")).toHaveValue("faild");
  });

  it("says when the list may be cut off", async () => {
    const rows = Array.from({ length: 100 }, () => transaction(1));
    fakeBackend({ "/api/users": USERS, ...transactionRoutes(1, rows) });
    openPage();

    const card = await findTableCard();
    expect(
      await card.findByText(/newest 100.*may be older ones/i),
    ).toBeInTheDocument();
  });
});

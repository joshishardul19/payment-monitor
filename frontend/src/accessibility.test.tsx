import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";
import { findAccessibilityProblems } from "./test/axe";
import {
  CHAI_IN_BENGALURU,
  fakeBackend,
  NOVEMBER,
  transaction,
  transactionRoutes,
  USERS,
} from "./test/fakes";

describe("Accessibility (axe)", () => {
  it("finds no problems on the full page", async () => {
    fakeBackend({
      "/api/users": USERS,
      ...transactionRoutes(1, [
        transaction(1, { status: "failed" }),
        transaction(1, CHAI_IN_BENGALURU),
      ]),
      "/api/users/1/summary?period=month": NOVEMBER,
    });
    render(<App />);
    // Three tables: the transactions, and the spending in INR and SGD.
    await screen.findByRole("table", { name: "Spending in SGD" });
    await screen.findByRole("table", { name: /asha/i });

    expect(await findAccessibilityProblems()).toEqual([]);
  });

  it("finds no problems when there is no data", async () => {
    fakeBackend({ "/api/users": USERS, ...transactionRoutes(1, []) });
    render(<App />);
    await screen.findByText("No spending in this period.");
    await waitFor(() => {
      expect(screen.getAllByText("No transactions yet.")).toHaveLength(2);
    });

    expect(await findAccessibilityProblems()).toEqual([]);
  });

  it("finds no problems when every card fails", async () => {
    fakeBackend({ "/api/users": USERS }, 500);
    render(<App />);
    await waitFor(() => {
      expect(screen.getAllByRole("alert")).toHaveLength(3);
    });

    expect(await findAccessibilityProblems()).toEqual([]);
  });
});

import { describe, expect, it } from "vitest";
import { formatLocalTime } from "./format";

describe("formatLocalTime", () => {
  it("shows the same moment in each country's own time", () => {
    const utc = "2026-11-30T03:15:00Z";

    expect(formatLocalTime(utc, "Asia/Kolkata", "en-GB")).toContain("08:45");
    expect(formatLocalTime(utc, "Asia/Singapore", "en-GB")).toContain("11:15");
  });

  it("uses the local date too, which can be a day ahead of UTC", () => {
    const text = formatLocalTime(
      "2026-11-30T20:00:00Z",
      "Asia/Kolkata",
      "en-GB",
    );

    expect(text).toContain("1 Dec 2026");
    expect(text).toContain("01:30");
  });
});

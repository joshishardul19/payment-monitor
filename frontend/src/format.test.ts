import { describe, expect, it } from "vitest";
import { formatDateRange, formatLocalTime, shiftDays } from "./format";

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

describe("formatDateRange", () => {
  // \s* because the spaces around the dash differ between versions of Node.
  it("shortens a range within one month", () => {
    const text = formatDateRange("2026-11-01", "2026-11-30", "en-GB");
    expect(text).toMatch(/^1\s*–\s*30 Nov 2026$/);
  });

  it("shows both years when the range crosses a new year", () => {
    const text = formatDateRange("2026-12-28", "2027-01-03", "en-GB");
    expect(text).toMatch(/^28 Dec 2026\s*–\s*3 Jan 2027$/);
  });

  it("shows a single day once", () => {
    const text = formatDateRange("2026-10-24", "2026-10-24", "en-GB");
    expect(text).toBe("24 Oct 2026");
  });
});

describe("shiftDays", () => {
  it("crosses months, years and leap days", () => {
    expect(shiftDays("2026-11-01", -1)).toBe("2026-10-31");
    expect(shiftDays("2026-12-31", 1)).toBe("2027-01-01");
    expect(shiftDays("2028-02-28", 1)).toBe("2028-02-29");
  });
});

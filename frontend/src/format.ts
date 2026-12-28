/**
 * A UTC time, shown as the clock read in the place where it happened.
 *
 * "2026-11-30T03:15:00Z" is 08:45 in Asia/Kolkata and 11:15 in Asia/Singapore.
 * The style (24-hour or AM/PM) follows the browser's language. Tests pass a
 * fixed `locale`, so they give the same answer on every computer.
 */
export function formatLocalTime(
  utc: string,
  timeZone: string,
  locale?: string,
): string {
  return new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone,
  }).format(new Date(utc));
}

/**
 * Two dates as one range: "1–30 Nov 2026". The same day twice is one date.
 *
 * "2026-11-01" is a calendar date without a time zone. JavaScript reads it as
 * midnight UTC, so it must be shown in UTC too. In New York's time zone it
 * would become 31 October.
 */
export function formatDateRange(
  from: string,
  to: string,
  locale?: string,
): string {
  return new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeZone: "UTC",
  }).formatRange(new Date(from), new Date(to));
}

/** shiftDays("2026-12-31", 1) is "2027-01-01". Works in UTC, as above. */
export function shiftDays(date: string, days: number): string {
  const result = new Date(date);
  result.setUTCDate(result.getUTCDate() + days);
  return result.toISOString().slice(0, 10);
}

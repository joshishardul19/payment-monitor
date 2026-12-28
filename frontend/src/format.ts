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

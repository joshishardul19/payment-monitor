import type { Option, TransactionOut } from "./api";

type Status = TransactionOut["status"];

// Record<Status, …> must have an entry for every status. If the backend adds
// one, TypeScript reports an error here until we decide how it looks.
export const STATUS_STYLES: Record<
  Status,
  { icon: string; label: string; color: string }
> = {
  success: {
    icon: "✓",
    label: "Success",
    color: "text-green-700 dark:text-green-400",
  },
  pending: {
    icon: "⏳",
    label: "Pending",
    color: "text-amber-700 dark:text-amber-400",
  },
  failed: {
    icon: "✕",
    label: "Failed",
    color: "text-red-700 dark:text-red-400",
  },
};

/** The same statuses, as choices for the filter dropdown. */
export const STATUS_OPTIONS: Option[] = Object.entries(STATUS_STYLES).map(
  ([key, { label }]) => ({ key, label }),
);

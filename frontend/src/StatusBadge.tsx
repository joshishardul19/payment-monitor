import type { TransactionOut } from "./api";

type Status = TransactionOut["status"];

// Record<Status, …> must have an entry for every status. If the backend adds
// one, TypeScript reports an error here until we decide how it looks.
const STYLES: Record<Status, { icon: string; label: string; color: string }> = {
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

/** A status as icon + word + colour, so it never depends on colour alone. */
function StatusBadge({ status }: { status: Status }) {
  const { icon, label, color } = STYLES[status];

  return (
    <span className={`text-sm font-medium whitespace-nowrap ${color}`}>
      {/* Hidden from screen readers: the word already says it. */}
      <span aria-hidden="true">{icon}</span> <span>{label}</span>
    </span>
  );
}

export default StatusBadge;

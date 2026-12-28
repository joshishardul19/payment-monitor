import type { TransactionOut } from "./api";
import { STATUS_STYLES } from "./status";

/** A status as icon + word + colour, so it never depends on colour alone. */
function StatusBadge({ status }: { status: TransactionOut["status"] }) {
  const { icon, label, color } = STATUS_STYLES[status];

  return (
    <span className={`text-sm font-medium whitespace-nowrap ${color}`}>
      {/* Hidden from screen readers: the word already says it. */}
      <span aria-hidden="true">{icon}</span> <span>{label}</span>
    </span>
  );
}

export default StatusBadge;

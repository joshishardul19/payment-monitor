import type { TransactionOut } from "./api";

/** "$12.00 SGD", or "+$3,000.00 SGD" in green for money coming in. */
function Amount({ transaction }: { transaction: TransactionOut }) {
  const { amount, direction } = transaction;
  const isCredit = direction === "credit";
  const color = isCredit
    ? "text-green-700 dark:text-green-400"
    : "text-gray-900 dark:text-gray-100";

  return (
    <span className="whitespace-nowrap">
      <span className={`font-medium tabular-nums ${color}`}>
        {`${isCredit ? "+" : ""}${amount.display}`}
      </span>{" "}
      <span className="text-xs">{amount.currency}</span>
    </span>
  );
}

export default Amount;

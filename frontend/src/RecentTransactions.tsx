import Amount from "./Amount";
import { RECENT_LIMIT, transactionsPath, type TransactionOut } from "./api";
import Card from "./Card";
import { formatLocalTime } from "./format";
import LoadError from "./LoadError";
import StatusBadge from "./StatusBadge";
import { useJson } from "./useJson";

/** The FR-01 widget: the user's 10 newest transactions. */
function RecentTransactions({ userId }: { userId: number }) {
  return (
    <Card title="Recent transactions">
      <RecentRows userId={userId} />
    </Card>
  );
}

function RecentRows({ userId }: { userId: number }) {
  const transactions = useJson<TransactionOut[]>(
    transactionsPath(userId, RECENT_LIMIT),
  );

  const rows = transactions.status === "done" ? transactions.data : [];

  let message = "";
  if (transactions.status === "loading") {
    message = "Loading transactions…";
  } else if (transactions.status === "done" && rows.length === 0) {
    message = "No transactions yet.";
  }

  return (
    <>
      {/* Always here, even when empty: screen readers announce a change inside
          a status line, but can miss one that has only just appeared. */}
      <p role="status">{message}</p>
      {transactions.status === "error" && (
        <LoadError state={transactions} what="transactions" />
      )}
      {rows.length > 0 && (
        // role="list": Safari stops announcing a list once its bullets are gone.
        <ul
          role="list"
          className="divide-y divide-gray-200 dark:divide-gray-800"
        >
          {rows.map((t) => (
            <li key={t.id} className="flex justify-between gap-4 py-3">
              <div>
                <p className="font-medium text-gray-900 dark:text-gray-100">
                  {t.merchant_name}
                </p>
                <p className="text-sm">
                  {t.payment_method.label} ·{" "}
                  <time dateTime={t.occurred_at}>
                    {formatLocalTime(t.occurred_at, t.location.time_zone)}
                  </time>{" "}
                  · {t.location.city}
                </p>
              </div>
              <div className="text-right">
                <p>
                  <Amount transaction={t} />
                </p>
                <p>
                  <StatusBadge status={t.status} />
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

export default RecentTransactions;

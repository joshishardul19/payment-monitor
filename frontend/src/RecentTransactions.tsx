import Amount from "./Amount";
import { RECENT_LIMIT, transactionsPath, type TransactionOut } from "./api";
import Card from "./Card";
import { formatLocalTime } from "./format";
import LoadMessage from "./LoadMessage";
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

  if (transactions.status !== "done") {
    return <LoadMessage state={transactions} what="transactions" />;
  }
  if (transactions.data.length === 0) {
    return <p>No transactions yet.</p>;
  }

  return (
    // role="list": Safari stops announcing a list once its bullets are removed.
    <ul role="list" className="divide-y divide-gray-200 dark:divide-gray-800">
      {transactions.data.map((t) => (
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
  );
}

export default RecentTransactions;

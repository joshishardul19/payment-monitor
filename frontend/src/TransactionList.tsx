import Amount from "./Amount";
import { TABLE_LIMIT, transactionsPath, type TransactionOut } from "./api";
import Card from "./Card";
import { formatLocalTime } from "./format";
import LoadMessage from "./LoadMessage";
import StatusBadge from "./StatusBadge";
import { useJson } from "./useJson";

interface Props {
  userId: number;
  userName: string;
}

/** The longer table. Step 4 adds the filters here. */
function TransactionList({ userId, userName }: Props) {
  return (
    <Card title="All transactions">
      <TransactionTable userId={userId} userName={userName} />
    </Card>
  );
}

function TransactionTable({ userId, userName }: Props) {
  const transactions = useJson<TransactionOut[]>(
    transactionsPath(userId, TABLE_LIMIT),
  );

  if (transactions.status !== "done") {
    return <LoadMessage state={transactions} what="transactions" />;
  }
  if (transactions.data.length === 0) {
    return <p>No transactions yet.</p>;
  }

  const cell = "px-3 py-2";
  return (
    // On a narrow phone the table scrolls sideways, not the whole page.
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <caption className="mb-2 text-left">
          {`${userName}'s latest ${transactions.data.length} transactions`}
        </caption>
        <thead className="text-gray-900 dark:text-gray-100">
          <tr>
            <th scope="col" className={cell}>
              Local time
            </th>
            <th scope="col" className={cell}>
              Where
            </th>
            <th scope="col" className={cell}>
              Merchant
            </th>
            <th scope="col" className={cell}>
              Method
            </th>
            <th scope="col" className={cell}>
              Status
            </th>
            <th scope="col" className={`${cell} text-right`}>
              Amount
            </th>
          </tr>
        </thead>
        <tbody>
          {transactions.data.map((t) => (
            <tr
              key={t.id}
              className="border-t border-gray-200 dark:border-gray-800"
            >
              <td className={`${cell} whitespace-nowrap`}>
                <time dateTime={t.occurred_at}>
                  {formatLocalTime(t.occurred_at, t.location.time_zone)}
                </time>
              </td>
              <td className={cell}>
                {`${t.location.city}, ${t.location.country}`}
              </td>
              <td className={cell}>{t.merchant_name}</td>
              <td className={cell}>{t.payment_method.label}</td>
              <td className={cell}>
                <StatusBadge status={t.status} />
              </td>
              <td className={`${cell} text-right`}>
                <Amount transaction={t} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default TransactionList;

import { transactionsPath, type TransactionOut } from "./api";
import { useJson } from "./useJson";

// `undefined` = the browser's own language and time zone.
// (Showing each row in its country's local time needs the zone from the API:
// on the M3 list.)
const dateTime = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
});

interface Props {
  userId: number;
  userName: string;
}

function TransactionList({ userId, userName }: Props) {
  const transactions = useJson<TransactionOut[]>(transactionsPath(userId));

  if (transactions.status === "loading") {
    return <p>Loading transactions…</p>;
  }
  if (transactions.status === "error") {
    return (
      <p role="alert">
        Could not load transactions ({transactions.message}). Is the backend
        running?
      </p>
    );
  }
  if (transactions.data.length === 0) {
    return <p>No transactions yet.</p>;
  }

  return (
    <table className="transactions">
      <caption>{`${userName}'s latest ${transactions.data.length} transactions`}</caption>
      <thead>
        <tr>
          <th scope="col">When</th>
          <th scope="col">Merchant</th>
          <th scope="col" className="amount">
            Amount
          </th>
          <th scope="col">Method</th>
          <th scope="col">Status</th>
          <th scope="col">Where</th>
        </tr>
      </thead>
      <tbody>
        {transactions.data.map((t) => (
          <tr key={t.id}>
            <td>{dateTime.format(new Date(t.occurred_at))}</td>
            <td>{t.merchant_name}</td>
            <td className={`amount ${t.direction}`}>
              {`${t.direction === "credit" ? "+" : ""}${t.amount.display}`}
            </td>
            <td>{t.payment_method}</td>
            <td className={`status-${t.status}`}>{t.status}</td>
            <td>{`${t.location.city}, ${t.location.country}`}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default TransactionList;

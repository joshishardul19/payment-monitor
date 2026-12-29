import Amount from "./Amount";
import {
  TABLE_LIMIT,
  transactionsPath,
  type Filters,
  type TransactionOut,
} from "./api";
import Card from "./Card";
import ErrorMessage from "./ErrorMessage";
import FilterBar from "./FilterBar";
import { datesInWrongOrder, hasFilters, readFilters } from "./filters";
import { formatLocalTime } from "./format";
import LoadError from "./LoadError";
import StatusBadge from "./StatusBadge";
import { useJson, type FetchState } from "./useJson";
import { useSearchParams } from "./useSearchParams";

interface Props {
  userId: number;
  userName: string;
}

/** The longer table, with its filters (FR-02). */
function TransactionList({ userId, userName }: Props) {
  const filters = readFilters(useSearchParams());

  return (
    <Card title="All transactions">
      <FilterBar filters={filters} />
      {datesInWrongOrder(filters) ? (
        <ErrorMessage>The start date is after the end date.</ErrorMessage>
      ) : (
        <TransactionTable
          userId={userId}
          userName={userName}
          filters={filters}
        />
      )}
    </Card>
  );
}

function TransactionTable({
  userId,
  userName,
  filters,
}: Props & { filters: Filters }) {
  const transactions = useJson<TransactionOut[]>(
    transactionsPath(userId, TABLE_LIMIT, filters),
    userId, // keep the old rows while new ones load, but only for this user
  );

  // 422: the backend is fine, but it refused a filter. The dropdowns can't cause
  // this, so it came from an old or mistyped link.
  if (transactions.status === "error" && transactions.httpStatus === 422) {
    return (
      <ErrorMessage>
        This link has a filter that isn't valid. Choose “Clear filters” to start
        again.
      </ErrorMessage>
    );
  }

  const rows = transactions.status === "done" ? transactions.data : [];
  const isOld = transactions.status === "done" && transactions.isOld;
  const cell = "px-3 py-2";
  return (
    <>
      {/* Always here, so screen readers announce every change inside it. */}
      <p role="status" className="mb-2 text-sm">
        {statusMessage(transactions, userName, hasFilters(filters))}
      </p>
      {transactions.status === "error" && (
        <LoadError state={transactions} what="transactions" />
      )}
      {rows.length > 0 && (
        // On a narrow phone the table scrolls sideways, not the whole page.
        // tabIndex lets you reach it with Tab, then scroll with the arrow keys.
        <div
          role="group"
          aria-label="Table, scrolls sideways"
          tabIndex={0}
          aria-busy={isOld}
          className={`overflow-x-auto ${isOld ? "opacity-60" : ""}`}
        >
          <table
            aria-label={`${userName}'s transactions`}
            className="w-full text-left text-sm"
          >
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
              {rows.map((t) => (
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
      )}
    </>
  );
}

/** The line above the table: what you're looking at, or why it is empty. */
function statusMessage(
  state: FetchState<TransactionOut[]>,
  userName: string,
  isFiltered: boolean,
): string {
  if (state.status === "error") {
    return ""; // LoadError says it
  }
  if (state.status === "loading") {
    return "Loading transactions…";
  }
  if (state.isOld) {
    return "Updating…";
  }

  const count = state.data.length;
  if (count === 0) {
    return isFiltered
      ? "No transactions match these filters."
      : "No transactions yet.";
  }
  const what = `${userName}'s ${isFiltered ? "matching " : ""}transactions`;
  return count < TABLE_LIMIT
    ? `${what}: ${count}`
    : `${what}: showing the newest ${count}. There may be older ones.`;
}

export default TransactionList;

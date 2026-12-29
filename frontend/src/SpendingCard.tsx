import { useId } from "react";
import {
  summaryPath,
  type Option,
  type Period,
  type SpendingOut,
  type SummaryOut,
} from "./api";
import Card from "./Card";
import ErrorMessage from "./ErrorMessage";
import { formatDateRange, shiftDays } from "./format";
import LoadError from "./LoadError";
import { FIELD_STYLE } from "./styles";
import { useJson, type FetchState } from "./useJson";
import { setSearchParams, useSearchParams } from "./useSearchParams";

// Record<Period, …>: if the API gets a new period, TypeScript asks for a label.
const PERIODS: Record<Period, string> = {
  day: "Day",
  week: "Week",
  month: "Month",
};
const PERIOD_OPTIONS: Option[] = Object.entries(PERIODS).map(
  ([key, label]) => ({ key, label }),
);

type Grouping = "category" | "payment_method";
const GROUPING_OPTIONS: Option[] = [
  { key: "category", label: "Category" },
  { key: "payment_method", label: "Payment method" },
];

/**
 * Spending in a day, week or month (FR-04).
 *
 * The choices are in the URL as period, summary_date and summary_by. The date
 * isn't just called "date", so it can't be confused with the table's date_from
 * and date_to.
 */
function SpendingCard({ userId }: { userId: number }) {
  const params = useSearchParams();
  const period = params.get("period") || "month";
  const date = params.get("summary_date") ?? "";
  const grouping: Grouping =
    params.get("summary_by") === "payment_method"
      ? "payment_method"
      : "category";

  const state = useJson<SummaryOut>(
    summaryPath(userId, period, date),
    userId, // keep the old amounts while new ones load, but only for this user
  );
  // Previous and Next need the dates of the newest answer, not of an old one.
  const summary = state.status === "done" && !state.isOld ? state.data : null;

  function showLatest() {
    const changes: Record<string, string> = { summary_date: "" };
    if (!Object.hasOwn(PERIODS, period)) {
      changes.period = ""; // a link with a wrong period: back to the default
    }
    setSearchParams(changes);
  }

  return (
    <Card title="Spending">
      <div className="mb-4 grid gap-3">
        <RadioGroup
          legend="Period"
          options={PERIOD_OPTIONS}
          value={period}
          onChange={(value) => setSearchParams({ period: value })}
        />
        <div className="flex flex-wrap items-center gap-2 text-sm">
          {/* Any day in the period will do, so the day just before this one
              starts is enough. The backend works out the rest. */}
          <NavButton
            label="Previous"
            isReady={summary !== null}
            onClick={() => {
              if (summary) {
                setSearchParams({
                  summary_date: shiftDays(summary.date_from, -1),
                });
              }
            }}
          />
          <NavButton
            label="Next"
            isReady={summary !== null}
            onClick={() => {
              if (summary) {
                setSearchParams({
                  summary_date: shiftDays(summary.date_to, 1),
                });
              }
            }}
          />
          <NavButton label="Latest" isReady onClick={showLatest} />
        </div>
        <RadioGroup
          legend="Show by"
          options={GROUPING_OPTIONS}
          value={grouping}
          onChange={(value) => setSearchParams({ summary_by: value })}
        />
      </div>
      <Summary state={state} grouping={grouping} />
      <p className="mt-4 text-xs">
        Successful payments only. Failed and pending ones aren't counted.
      </p>
    </Card>
  );
}

function Summary({
  state,
  grouping,
}: {
  state: FetchState<SummaryOut>;
  grouping: Grouping;
}) {
  // 422: the backend refused the period or the date, so the link is wrong.
  if (state.status === "error" && state.httpStatus === 422) {
    return (
      <ErrorMessage>
        This link has a period or date that isn't valid. Choose “Latest” to
        start again.
      </ErrorMessage>
    );
  }

  const summary = state.status === "done" ? state.data : null;
  const isOld = state.status === "done" && state.isOld;
  return (
    <>
      {/* Always here, so screen readers announce every change inside it. */}
      <div role="status" className="mb-3">
        {state.status === "loading" && <p>Loading spending…</p>}
        {summary && (
          <p className="font-medium text-gray-900 dark:text-gray-100">
            {formatDateRange(summary.date_from, summary.date_to)}
          </p>
        )}
        {summary?.spending.length === 0 && <p>No spending in this period.</p>}
      </div>
      {state.status === "error" && <LoadError state={state} what="spending" />}
      {summary && summary.spending.length > 0 && (
        // As many columns as fit: two currencies sit side by side.
        <div
          aria-busy={isOld}
          className={`grid grid-cols-[repeat(auto-fit,minmax(12rem,1fr))] gap-6 ${isOld ? "opacity-60" : ""}`}
        >
          {summary.spending.map((s) => (
            <SpendingTable
              key={s.total.currency}
              spending={s}
              grouping={grouping}
            />
          ))}
        </div>
      )}
    </>
  );
}

/** One currency. Every amount is shown exactly as the backend sent it. */
function SpendingTable({
  spending,
  grouping,
}: {
  spending: SpendingOut;
  grouping: Grouping;
}) {
  const isByCategory = grouping === "category";
  const groups = isByCategory
    ? spending.by_category
    : spending.by_payment_method;
  const amountStyle = "py-1 text-right whitespace-nowrap tabular-nums";

  return (
    <table className="w-full self-start text-left text-sm">
      <caption className="mb-1 text-left">
        {`Spending in ${spending.total.currency}`}
      </caption>
      <thead className="text-gray-900 dark:text-gray-100">
        <tr>
          <th scope="col" className="py-1">
            {isByCategory ? "Category" : "Method"}
          </th>
          <th scope="col" className="py-1 text-right">
            Spent
          </th>
        </tr>
      </thead>
      <tbody>
        {groups.map((group) => (
          <tr
            key={group.key}
            className="border-t border-gray-200 dark:border-gray-800"
          >
            <th scope="row" className="py-1 font-normal">
              {group.label}
            </th>
            <td className={amountStyle}>{group.amount.display}</td>
          </tr>
        ))}
      </tbody>
      <tfoot className="border-t-2 border-gray-400 font-semibold text-gray-900 dark:border-gray-600 dark:text-gray-100">
        <tr>
          <th scope="row" className="py-1">
            Total
          </th>
          <td className={amountStyle}>{spending.total.display}</td>
        </tr>
      </tfoot>
    </table>
  );
}

function RadioGroup({
  legend,
  options,
  value,
  onChange,
}: {
  legend: string;
  options: Option[];
  value: string;
  onChange: (value: string) => void;
}) {
  // Radio buttons with the same name are one group: only one can be chosen,
  // and the arrow keys move between them.
  const name = useId();

  return (
    <fieldset className="flex flex-wrap gap-4 text-sm">
      <legend className="sr-only">{legend}</legend>
      {options.map((option) => (
        <label key={option.key} className="flex items-center gap-1.5">
          <input
            type="radio"
            name={name}
            value={option.key}
            checked={option.key === value}
            onChange={() => onChange(option.key)}
          />
          {option.label}
        </label>
      ))}
    </fieldset>
  );
}

function NavButton({
  label,
  isReady,
  onClick,
}: {
  label: string;
  isReady: boolean;
  onClick: () => void;
}) {
  return (
    // aria-disabled, not disabled: a disabled button loses the keyboard focus,
    // so you couldn't press Previous several times in a row.
    <button
      type="button"
      aria-disabled={!isReady}
      onClick={onClick}
      className={`${FIELD_STYLE} cursor-pointer`}
    >
      {label}
    </button>
  );
}

export default SpendingCard;

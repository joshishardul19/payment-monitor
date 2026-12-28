import { useId, useState } from "react";
import {
  OPTIONS_PATH,
  type Filters,
  type Option,
  type OptionsOut,
} from "./api";
import { NO_FILTERS } from "./filters";
import LoadMessage from "./LoadMessage";
import { STATUS_OPTIONS } from "./status";
import { FIELD_STYLE } from "./styles";
import { useJson } from "./useJson";
import { setSearchParams } from "./useSearchParams";

// The same limits as FilterDate in backend/src/payment_monitor/filters.py.
const MIN_DATE = "2000-01-01";
const MAX_DATE = "2099-12-31";

/** The filters for the table (FR-02). Every change goes straight to the URL. */
function FilterBar({ filters }: { filters: Filters }) {
  const options = useJson<OptionsOut>(OPTIONS_PATH);
  const choices = options.status === "done" ? options.data : null;

  return (
    <div role="group" aria-label="Filters" className="mb-5 grid gap-3">
      {options.status === "error" && (
        <LoadMessage state={options} what="filter choices" />
      )}
      <div className="grid grid-cols-2 items-end gap-3 sm:grid-cols-4">
        <FilterSelect
          label="Country"
          value={filters.country}
          options={choices?.countries ?? []}
          onChange={(country) => setSearchParams({ country })}
        />
        <FilterSelect
          label="Currency"
          value={filters.currency}
          options={choices?.currencies ?? []}
          onChange={(currency) => setSearchParams({ currency })}
        />
        <FilterSelect
          label="Method"
          value={filters.payment_method}
          options={choices?.payment_methods ?? []}
          onChange={(payment_method) => setSearchParams({ payment_method })}
        />
        <FilterSelect
          label="Category"
          value={filters.category}
          options={choices?.categories ?? []}
          onChange={(category) => setSearchParams({ category })}
        />
        <FilterSelect
          label="Status"
          value={filters.status}
          options={STATUS_OPTIONS}
          onChange={(status) => setSearchParams({ status })}
        />
        <FilterDate
          label="From"
          value={filters.date_from}
          onChange={(date_from) => setSearchParams({ date_from })}
        />
        <FilterDate
          label="To"
          value={filters.date_to}
          onChange={(date_to) => setSearchParams({ date_to })}
        />
        <button
          type="button"
          onClick={() => setSearchParams(NO_FILTERS)}
          className={`${FIELD_STYLE} cursor-pointer`}
        >
          Clear filters
        </button>
      </div>
    </div>
  );
}

interface FieldProps {
  label: string;
  value: string; // "" = not filtering
  onChange: (value: string) => void;
}

function FilterSelect({
  label,
  value,
  options,
  onChange,
}: FieldProps & { options: Option[] }) {
  const id = useId();
  // True while the choices are loading, or when the link has a wrong value.
  // Show it as it is: "Any" would hide a filter that is switched on.
  const isUnlisted = value !== "" && !options.some((o) => o.key === value);

  return (
    <p className="grid gap-1 text-sm">
      <label htmlFor={id}>{label}</label>
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className={FIELD_STYLE}
      >
        <option value="">Any</option>
        {isUnlisted && <option value={value}>{value}</option>}
        {options.map((option) => (
          <option key={option.key} value={option.key}>
            {option.label}
          </option>
        ))}
      </select>
    </p>
  );
}

function FilterDate({ label, value, onChange }: FieldProps) {
  const id = useId();
  // What the box shows. It can be ahead of the filter: while someone types the
  // year 2026, some browsers report 0002, 0020 and 0202 first.
  const [draft, setDraft] = useState(value);

  // The filter changed (Back button, "Clear filters"), so the box follows it.
  const [lastValue, setLastValue] = useState(value);
  if (value !== lastValue) {
    setLastValue(value);
    setDraft(value);
  }

  function handleChange(next: string) {
    setDraft(next);
    if (next === "" || (next >= MIN_DATE && next <= MAX_DATE)) {
      onChange(next);
    }
  }

  return (
    <p className="grid gap-1 text-sm">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type="date"
        min={MIN_DATE}
        max={MAX_DATE}
        value={draft}
        onChange={(event) => handleChange(event.target.value)}
        className={FIELD_STYLE}
      />
    </p>
  );
}

export default FilterBar;

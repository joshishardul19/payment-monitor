import type { FilterName, Filters } from "./api";

export const NO_FILTERS: Filters = {
  country: "",
  currency: "",
  payment_method: "",
  category: "",
  status: "",
  date_from: "",
  date_to: "",
};

/** Read the filters from the page's URL. They have the same names as the API's. */
export function readFilters(params: URLSearchParams): Filters {
  const read = (name: FilterName) => params.get(name) ?? "";
  // Written out one by one, so TypeScript reports an error here if the API
  // gets a new filter and we forget it.
  return {
    country: read("country"),
    currency: read("currency"),
    payment_method: read("payment_method"),
    category: read("category"),
    status: read("status"),
    date_from: read("date_from"),
    date_to: read("date_to"),
  };
}

export function hasFilters(filters: Filters): boolean {
  return Object.values(filters).some((value) => value !== "");
}

/** Dates look like "2026-10-24", so comparing them as text is correct. */
export function datesInWrongOrder({ date_from, date_to }: Filters): boolean {
  return date_from !== "" && date_to !== "" && date_from > date_to;
}

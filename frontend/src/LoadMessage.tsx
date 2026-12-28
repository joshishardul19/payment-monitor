import type { FetchState } from "./useJson";

interface Props {
  state: Exclude<FetchState<never>, { status: "done" }>;
  what: string; // "users", "transactions"
}

/** What to show while data is loading, or when it could not be loaded. */
function LoadMessage({ state, what }: Props) {
  if (state.status === "loading") {
    return <p>{`Loading ${what}…`}</p>;
  }
  return (
    <p role="alert" className="text-red-700 dark:text-red-400">
      {`Could not load ${what} (${state.message}). Is the backend running?`}
    </p>
  );
}

export default LoadMessage;

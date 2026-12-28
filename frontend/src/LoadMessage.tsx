import ErrorMessage from "./ErrorMessage";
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
    <ErrorMessage>
      {`Could not load ${what} (${state.message}). Is the backend running?`}
    </ErrorMessage>
  );
}

export default LoadMessage;

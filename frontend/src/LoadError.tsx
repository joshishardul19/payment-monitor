import ErrorMessage from "./ErrorMessage";
import { FIELD_STYLE } from "./styles";
import type { FetchState } from "./useJson";

interface Props {
  state: Extract<FetchState<never>, { status: "error" }>;
  what: string; // "users", "transactions"
}

/** Says what could not be loaded, with a button to try only that again. */
function LoadError({ state, what }: Props) {
  return (
    <div className="grid justify-items-start gap-2">
      <ErrorMessage>
        {`Could not load ${what} (${state.message}). Is the backend running?`}
      </ErrorMessage>
      <button
        type="button"
        onClick={state.retry}
        className={`${FIELD_STYLE} cursor-pointer text-sm`}
      >
        Try again
        {/* Several cards can fail at once: say which one this button is for. */}
        <span className="sr-only">{` to load ${what}`}</span>
      </button>
    </div>
  );
}

export default LoadError;

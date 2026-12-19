import { useEffect, useState } from "react";
import { getJson } from "./api";

export type FetchState<T> =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "done"; data: T };

type Settled<T> = Exclude<FetchState<T>, { status: "loading" }>;

/**
 * Load JSON from `path`, and load again whenever `path` changes.
 *
 * "loading" is never stored, it is worked out: if the last answer we have is
 * for a different path (or there is none yet), we are still loading.
 */
export function useJson<T>(path: string): FetchState<T> {
  const [answer, setAnswer] = useState<{
    path: string;
    state: Settled<T>;
  } | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    getJson<T>(path, controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) {
          setAnswer({ path, state: { status: "done", data } });
        }
      },
      (error: unknown) => {
        if (!controller.signal.aborted) {
          const message =
            error instanceof Error ? error.message : String(error);
          setAnswer({ path, state: { status: "error", message } });
        }
      },
    );

    // Cleanup runs when `path` changes or the component goes away: cancel the
    // old request, so a slow answer for Asha can't replace Ravi's rows.
    return () => {
      controller.abort();
    };
  }, [path]);

  return answer?.path === path ? answer.state : { status: "loading" };
}

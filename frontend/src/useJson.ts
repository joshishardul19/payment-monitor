import { useEffect, useState } from "react";
import { getJson, HttpError } from "./api";

export type FetchState<T> =
  | { status: "loading" }
  // httpStatus is missing when there was no answer at all.
  | {
      status: "error";
      message: string;
      httpStatus?: number;
      retry: () => void;
    }
  // isOld: this is the previous answer, shown while the new one loads.
  | { status: "done"; data: T; isOld: boolean };

/** The last answer we got, and which request it belongs to. */
interface Answer<T> {
  path: string;
  attempt: number;
  owner: number | undefined;
  result:
    { ok: true; data: T } | { ok: false; message: string; httpStatus?: number };
}

/**
 * Load JSON from `path`, and load again whenever `path` changes.
 *
 * "loading" is never stored, it is worked out: if the last answer we have is
 * for a different request (or there is none yet), we are still loading.
 *
 * `owner` is the id of the user whose data this is. With it, the old data stays
 * on screen while new data for the SAME user loads, so the page doesn't jump.
 * Data of one user is never shown for another. Without it, old data always goes.
 */
export function useJson<T>(path: string, owner?: number): FetchState<T> {
  const [attempt, setAttempt] = useState(1); // "Try again" adds one
  const [answer, setAnswer] = useState<Answer<T> | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    getJson<T>(path, controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) {
          setAnswer({ path, attempt, owner, result: { ok: true, data } });
        }
      },
      (error: unknown) => {
        if (!controller.signal.aborted) {
          const message =
            error instanceof Error ? error.message : String(error);
          const httpStatus =
            error instanceof HttpError ? error.status : undefined;
          setAnswer({
            path,
            attempt,
            owner,
            result: { ok: false, message, httpStatus },
          });
        }
      },
    );

    // Cleanup runs when `path` changes or the component goes away: cancel the
    // old request, so a slow answer for Asha can't replace Ravi's rows.
    return () => {
      controller.abort();
    };
  }, [path, attempt, owner]);

  if (answer === null) {
    return { status: "loading" };
  }

  const { result } = answer;
  const isCurrent =
    answer.path === path &&
    answer.attempt === attempt &&
    answer.owner === owner;

  if (isCurrent && !result.ok) {
    return {
      status: "error",
      message: result.message,
      httpStatus: result.httpStatus,
      retry: () => setAttempt((n) => n + 1),
    };
  }
  const canStay = owner !== undefined && answer.owner === owner;
  if (result.ok && (isCurrent || canStay)) {
    return { status: "done", data: result.data, isOld: !isCurrent };
  }
  return { status: "loading" };
}

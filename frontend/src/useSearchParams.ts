import { useSyncExternalStore } from "react";

// The browser announces Back and Forward ("popstate"), but not our own
// pushState calls. So we announce those ourselves, with this event.
const URL_CHANGED = "payment-monitor:url-changed";

/**
 * The part of the page's URL after "?", kept up to date.
 *
 * The URL is the only place this state lives. Nothing is copied into useState,
 * so the page and the URL can't disagree.
 */
export function useSearchParams(): URLSearchParams {
  const search = useSyncExternalStore(subscribe, () => window.location.search);
  return new URLSearchParams(search);
}

/**
 * Change some parameters and leave the others alone. "" removes one.
 *
 * pushState adds a step to the browser's history without loading a page, so
 * the Back button undoes one change at a time.
 */
export function setSearchParams(changes: Record<string, string>): void {
  const params = new URLSearchParams(window.location.search);
  for (const [name, value] of Object.entries(changes)) {
    if (value) {
      params.set(name, value);
    } else {
      params.delete(name);
    }
  }

  const query = params.toString();
  const search = query ? `?${query}` : "";
  if (search === window.location.search) {
    return; // nothing changed: don't add a useless Back step
  }
  window.history.pushState(null, "", window.location.pathname + search);
  window.dispatchEvent(new Event(URL_CHANGED));
}

function subscribe(onChange: () => void): () => void {
  window.addEventListener("popstate", onChange);
  window.addEventListener(URL_CHANGED, onChange);
  return () => {
    window.removeEventListener("popstate", onChange);
    window.removeEventListener(URL_CHANGED, onChange);
  };
}

// Adds DOM matchers such as toBeInTheDocument() to Vitest's expect().
import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

afterEach(() => {
  // Remove whatever a test rendered, so the next test starts with an empty page.
  cleanup();
  // Give the next test the real fetch, and a URL without filters.
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

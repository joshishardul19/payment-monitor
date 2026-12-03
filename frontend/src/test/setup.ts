// Adds DOM matchers such as toBeInTheDocument() to Vitest's expect().
import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Remove whatever a test rendered, so the next test starts with an empty page.
afterEach(() => {
  cleanup();
});

/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    // A fake browser (jsdom) so components can render without opening Chrome.
    environment: "jsdom",
    // Runs before every test file: adds matchers like toBeInTheDocument().
    setupFiles: ["./src/test/setup.ts"],
  },
});

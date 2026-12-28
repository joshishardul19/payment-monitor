/// <reference types="vitest/config" />
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      // `npm run dev` only: the browser asks Vite for /api/..., and Vite passes
      // it to FastAPI. One origin for the browser, so no CORS setup needed.
      "/api": "http://127.0.0.1:8000",
    },
  },
  test: {
    // A fake browser (jsdom) so components can render without opening Chrome.
    environment: "jsdom",
    // Runs before every test file: adds matchers like toBeInTheDocument().
    setupFiles: ["./src/test/setup.ts"],
  },
});

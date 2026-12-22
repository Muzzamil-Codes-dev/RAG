import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const API = "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/ask": API, "/contracts": API, "/evaluation": API, "/health": API, "/summaries": API },
  },
  test: { environment: "jsdom" },
});

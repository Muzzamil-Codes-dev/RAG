import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const API = "http://localhost:8000";
const PATHS = [
  "/ask", "/auth", "/contracts", "/evaluation", "/release-check", "/status", "/summaries", "/usage",
];

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: Object.fromEntries(PATHS.map((path) => [path, API])),
  },
  test: { environment: "jsdom" },
});

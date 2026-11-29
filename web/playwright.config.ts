import { defineConfig } from "@playwright/test";

// Start the backend (port 8080) and `npm run dev` (port 3000) first, then `npm run e2e`.
export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  use: { baseURL: process.env.E2E_BASE_URL || "http://localhost:3000", channel: "chrome", viewport: { width: 1600, height: 1000 } },
  reporter: [["list"]],
});

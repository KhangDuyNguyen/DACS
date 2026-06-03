// Playwright config — PoseFit E2E tests (Giai đoạn 6)
//
// Prerequisites:
//   - Backend chạy:  uvicorn backend.main:app --port 8000
//   - Frontend serve: docker compose up nginx (port 8080)
//     hoặc Live Server (port 5500)
//
// Run:
//   npm install
//   npx playwright install chromium
//   npx playwright test

const { defineConfig, devices } = require("@playwright/test");

const FRONTEND_URL = process.env.E2E_FRONTEND_URL || "http://localhost:8080";
const BACKEND_URL  = process.env.E2E_BACKEND_URL  || "http://localhost:8000";

module.exports = defineConfig({
  testDir: "./tests_e2e",
  timeout: 30_000,
  expect: { timeout: 5_000 },

  fullyParallel: false,    // tests share DB state (register/login)
  retries: process.env.CI ? 1 : 0,
  workers: 1,

  reporter: [["list"], ["html", { open: "never" }]],

  use: {
    baseURL: FRONTEND_URL,
    headless: !!process.env.CI,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    actionTimeout: 10_000,
    extraHTTPHeaders: {
      "Accept": "application/json, text/html",
    },
  },

  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],

  // Note: webServer config commented vì stack chạy qua docker-compose / Live Server
  // webServer: [
  //   { command: "uvicorn backend.main:app", port: 8000, reuseExistingServer: true },
  // ],
});

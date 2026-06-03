// Vitest config — PoseFit frontend unit tests (Giai đoạn 6).
//
// Run:
//   npm install
//   npm run test:frontend
//
// Tests pure logic: api request builder, cart-store, validators.
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "jsdom",
    include: ["frontend/__tests__/**/*.test.js"],
    globals: true,
    setupFiles: ["./frontend/__tests__/setup.js"],
  },
});

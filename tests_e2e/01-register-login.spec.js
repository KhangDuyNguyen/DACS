// E2E: register + login + dashboard access
// Yêu cầu: backend chạy + seed sạch + email unique random
const { test, expect } = require("@playwright/test");

test.describe("Register + Login flow", () => {
  test("đăng ký user mới → vào dashboard", async ({ page }) => {
    const rand = Date.now().toString(36);
    const email = `e2e_${rand}@test.com`;
    const username = `e2e_${rand}`;

    await page.goto("/index.html");

    // Click "Đăng ký" button
    await page.click("#btn-register");
    await page.waitForSelector(".auth-modal", { state: "visible" });

    // Make sure register tab active
    await page.click('.tab[data-tab="register"]');

    // Fill form
    await page.fill('input[name="username"]', username);
    await page.fill('input[name="email"]', email);
    await page.fill('input[name="password"]', "Pass@1234");
    await page.fill('input[name="full_name"]', "E2E Test User");

    // Submit
    await Promise.all([
      page.waitForURL("**/dashboard.html", { timeout: 10_000 }),
      page.click('#auth-form button[type="submit"]'),
    ]);

    // Verify dashboard loaded
    await expect(page).toHaveURL(/dashboard\.html/);
    await expect(page.locator("#user-name")).toBeVisible();
  });

  test("login với existing user vana@example.com", async ({ page }) => {
    await page.goto("/index.html");
    await page.click("#btn-login");
    await page.waitForSelector(".auth-modal", { state: "visible" });

    await page.click('.tab[data-tab="login"]');
    await page.fill('input[name="email"]', "vana@example.com");
    await page.fill('input[name="password"]', "User@123");

    await Promise.all([
      page.waitForURL("**/dashboard.html", { timeout: 10_000 }),
      page.click('#auth-form button[type="submit"]'),
    ]);

    // localStorage có token
    const token = await page.evaluate(() => localStorage.getItem("posefit_token"));
    expect(token).toBeTruthy();
    expect(token.split(".")).toHaveLength(3);  // JWT format
  });

  test("login sai password → toast lỗi, không redirect", async ({ page }) => {
    await page.goto("/index.html");
    await page.click("#btn-login");
    await page.waitForSelector(".auth-modal", { state: "visible" });

    await page.fill('input[name="email"]', "vana@example.com");
    await page.fill('input[name="password"]', "WRONG@123");
    await page.click('#auth-form button[type="submit"]');

    // Vẫn ở index.html (không redirect)
    await page.waitForTimeout(800);
    expect(page.url()).toContain("index.html");

    // Toast hoặc form-error hiển thị
    const errorVisible = await page.locator(".toast-error, .form-error.show").first().isVisible().catch(() => false);
    expect(errorVisible).toBeTruthy();
  });
});

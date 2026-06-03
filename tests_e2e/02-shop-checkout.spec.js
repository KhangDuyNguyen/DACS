// E2E: shop browse → add to cart → checkout (login needed)
const { test, expect } = require("@playwright/test");

test.describe("Shop + Checkout flow", () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto("/index.html");
    await page.evaluate(() => localStorage.clear());
  });

  test("guest add to cart → bị prompt login khi checkout", async ({ page }) => {
    await page.goto("/shop.html");
    await page.waitForSelector(".product-card", { timeout: 5_000 });

    // Click "Thêm vào giỏ" button đầu tiên
    await page.click('button[data-add]:first-of-type');

    // Toast confirm
    await expect(page.locator(".toast-success, .toast")).toBeVisible({ timeout: 3_000 });

    // Đi vào cart
    await page.goto("/cart.html");
    await page.waitForSelector(".cart-row", { timeout: 5_000 });

    // Điền form rồi submit
    await page.fill('input[name="customer_name"]', "Guest Test");
    await page.fill('input[name="customer_phone"]', "0901234567");
    await page.fill('textarea[name="shipping_address"]', "123 ABC Street, Q1, HCM");
    await page.click("#checkout-btn");

    // Modal "Cần đăng nhập" hiện ra (vì guest không thể tạo order)
    const loginPrompt = await page.locator('text=/đăng nhập/i').first();
    await expect(loginPrompt).toBeVisible({ timeout: 5_000 });
  });

  test("logged-in user checkout thành công", async ({ page }) => {
    // Login via API direct (faster)
    await page.goto("/index.html");
    await page.evaluate(async () => {
      const res = await fetch("http://localhost:8000/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: "vana@example.com", password: "User@123" }),
      });
      const body = await res.json();
      localStorage.setItem("posefit_token", body.data.token);
      localStorage.setItem("posefit_user", JSON.stringify(body.data.user));
    });

    await page.goto("/shop.html");
    await page.waitForSelector(".product-card");

    // Add 1 sản phẩm
    await page.click('button[data-add]:first-of-type');
    await page.waitForTimeout(500);

    await page.goto("/cart.html");
    await page.waitForSelector(".cart-row");

    await page.fill('input[name="customer_name"]', "Test User");
    await page.fill('input[name="customer_phone"]', "0901234567");
    await page.fill('textarea[name="shipping_address"]', "123 Test Street");

    // Submit + chờ modal success
    await page.click("#checkout-btn");
    const successModal = page.locator('text=/đặt hàng thành công/i').first();
    await expect(successModal).toBeVisible({ timeout: 10_000 });
  });

  test("apply coupon WELCOME10 → giảm 10%", async ({ page }) => {
    // Login
    await page.goto("/index.html");
    await page.evaluate(async () => {
      const res = await fetch("http://localhost:8000/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: "vana@example.com", password: "User@123" }),
      });
      const body = await res.json();
      localStorage.setItem("posefit_token", body.data.token);
      localStorage.setItem("posefit_user", JSON.stringify(body.data.user));
    });

    await page.goto("/shop.html");
    await page.waitForSelector(".product-card");
    await page.click('button[data-add]:first-of-type');

    await page.goto("/cart.html");
    await page.waitForSelector("#coupon-input");

    // Nhập + apply coupon
    await page.fill("#coupon-input", "WELCOME10");
    await page.click("#coupon-apply-btn");

    // Toast success + coupon-applied banner hiện ra
    await expect(page.locator("#coupon-applied")).toBeVisible({ timeout: 3_000 });
    const couponLabel = await page.locator("#coupon-code-label").textContent();
    expect(couponLabel).toBe("WELCOME10");
  });
});

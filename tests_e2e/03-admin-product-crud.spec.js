// E2E: admin login → tạo product → sửa → xoá
const { test, expect } = require("@playwright/test");

test.describe("Admin product CRUD", () => {
  test.beforeEach(async ({ page }) => {
    // Login admin qua API
    await page.goto("/index.html");
    await page.evaluate(async () => {
      const res = await fetch("http://localhost:8000/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: "admin@posefit.vn", password: "Admin@123" }),
      });
      const body = await res.json();
      localStorage.setItem("posefit_token", body.data.token);
      localStorage.setItem("posefit_user", JSON.stringify(body.data.user));
    });
  });

  test("admin có thể vào admin panel", async ({ page }) => {
    await page.goto("/admin/index.html");
    // Admin panel có heading hoặc stat cards
    await expect(page.locator("body")).toBeVisible();
    const stats = await page.evaluate(async () => {
      const token = localStorage.getItem("posefit_token");
      const res = await fetch("http://localhost:8000/api/admin/stats", {
        headers: { Authorization: "Bearer " + token },
      });
      return res.status;
    });
    expect(stats).toBe(200);
  });

  test("admin tạo product mới qua API", async ({ page }) => {
    const rand = Date.now();
    const result = await page.evaluate(async (rand) => {
      const token = localStorage.getItem("posefit_token");
      const res = await fetch("http://localhost:8000/api/admin/products", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer " + token,
        },
        body: JSON.stringify({
          name: `E2E Test Product ${rand}`,
          category: "Thiết bị",
          price: 199000,
          stock_qty: 5,
          description: "Created by e2e test",
        }),
      });
      const body = await res.json();
      return { status: res.status, productId: body.data && body.data.product_id };
    }, rand);

    expect(result.status).toBe(200);
    expect(result.productId).toBeGreaterThan(0);

    // Xoá ngay
    const deleteStatus = await page.evaluate(async (pid) => {
      const token = localStorage.getItem("posefit_token");
      const res = await fetch(`http://localhost:8000/api/admin/products/${pid}`, {
        method: "DELETE",
        headers: { Authorization: "Bearer " + token },
      });
      return res.status;
    }, result.productId);

    expect(deleteStatus).toBe(200);
  });

  test("user thường KHÔNG vào được admin endpoints", async ({ page }) => {
    // Logout admin, login user thường
    await page.evaluate(async () => {
      const res = await fetch("http://localhost:8000/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: "vana@example.com", password: "User@123" }),
      });
      const body = await res.json();
      localStorage.setItem("posefit_token", body.data.token);
    });

    const status = await page.evaluate(async () => {
      const token = localStorage.getItem("posefit_token");
      const res = await fetch("http://localhost:8000/api/admin/stats", {
        headers: { Authorization: "Bearer " + token },
      });
      return res.status;
    });

    expect(status).toBe(403);
  });
});

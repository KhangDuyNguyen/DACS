/**
 * Vitest — PoseFitAPI request builder (Giai đoạn 6).
 *
 * Verify:
 *   - Authorization header được set khi có token
 *   - JSON body được serialize đúng
 *   - Query string được build đúng
 *   - 401/422/500 raise ApiError với message từ response
 */
import { describe, it, expect, beforeEach, vi } from "vitest";
import fs from "node:fs";
import path from "node:path";

function loadApi() {
  // Default API_BASE
  localStorage.setItem("posefit_api_base", "http://test.local");

  const src = fs.readFileSync(path.resolve(__dirname, "../js/api.js"), "utf-8");
  const fn = new Function("window", src);
  fn(window);
}

function mockFetch(status, body) {
  global.fetch = vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  });
}

beforeEach(() => {
  localStorage.clear();
  loadApi();
});

describe("PoseFitAPI base config", () => {
  it("exposes base from localStorage", () => {
    expect(window.PoseFitAPI.base).toBe("http://test.local");
  });

  it("getToken empty by default", () => {
    expect(window.PoseFitAPI.getToken()).toBe("");
  });
});

describe("PoseFitAPI request — auth header", () => {
  it("login does NOT send Authorization (no token yet)", async () => {
    mockFetch(200, { success: true, data: { token: "abc.def.ghi" } });
    await window.PoseFitAPI.login({ email: "a@b.com", password: "Pass@1234" });

    const [url, init] = global.fetch.mock.calls[0];
    expect(url).toBe("http://test.local/api/auth/login");
    expect(init.headers.Authorization).toBeUndefined();
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual({ email: "a@b.com", password: "Pass@1234" });
  });

  it("authenticated request sends Bearer header", async () => {
    localStorage.setItem("posefit_token", "MY_TOKEN_xyz");
    mockFetch(200, { success: true, data: {} });

    await window.PoseFitAPI.me();
    const [, init] = global.fetch.mock.calls[0];
    expect(init.headers.Authorization).toBe("Bearer MY_TOKEN_xyz");
  });

  it("setToken / clearToken work", () => {
    window.PoseFitAPI.setToken("X1");
    expect(window.PoseFitAPI.getToken()).toBe("X1");
    window.PoseFitAPI.clearToken();
    expect(window.PoseFitAPI.getToken()).toBe("");
  });
});

describe("PoseFitAPI error handling", () => {
  it("4xx raises ApiError with message from body", async () => {
    mockFetch(401, { success: false, message: "Token invalid" });
    await expect(window.PoseFitAPI.me()).rejects.toMatchObject({
      status: 401,
      message: "Token invalid",
    });
  });

  it("500 with empty body raises generic message", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: false, status: 500,
      json: async () => { throw new Error("no body"); },
    });
    await expect(window.PoseFitAPI.me()).rejects.toMatchObject({
      status: 500,
    });
  });

  it("network failure raises ApiError status=0", async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error("ECONNREFUSED"));
    await expect(window.PoseFitAPI.me()).rejects.toMatchObject({
      status: 0,
    });
  });
});

describe("PoseFitAPI query string builder", () => {
  it("products({category, sort}) builds correct URL", async () => {
    mockFetch(200, { success: true, data: { items: [] } });
    await window.PoseFitAPI.products({ category: "Thiết bị", sort: "price_asc" });
    const [url] = global.fetch.mock.calls[0];
    expect(url).toContain("category=Thi%E1%BA%BFt%20b%E1%BB%8B");
    expect(url).toContain("sort=price_asc");
  });

  it("ignores empty/null params", async () => {
    mockFetch(200, { success: true, data: {} });
    await window.PoseFitAPI.products({ category: "", search: null, sort: "newest" });
    const [url] = global.fetch.mock.calls[0];
    expect(url).not.toContain("category=");
    expect(url).not.toContain("search=");
    expect(url).toContain("sort=newest");
  });
});

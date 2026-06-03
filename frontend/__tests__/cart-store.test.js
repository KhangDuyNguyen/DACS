/**
 * Vitest — Cart store (Giai đoạn 6).
 */
import { describe, it, expect, beforeEach, vi } from "vitest";
import fs from "node:fs";
import path from "node:path";

function loadCartStore() {
  // Mock Auth + Toast trước khi load cart-store (tránh undefined error)
  window.Auth = { isLoggedIn: () => false };
  window.Toast = { success: vi.fn(), error: vi.fn(), info: vi.fn(), warn: vi.fn() };
  window.PoseFitAPI = {
    cartSync: vi.fn().mockResolvedValue({ data: { items: [], merged: 0 } }),
    cartClear: vi.fn().mockResolvedValue({}),
  };

  const src = fs.readFileSync(
    path.resolve(__dirname, "../js/cart-store.js"),
    "utf-8",
  );
  const fn = new Function("window", src);
  fn(window);
}

beforeEach(() => {
  localStorage.clear();
  loadCartStore();
});

describe("Cart store — read/write localStorage", () => {
  it("starts empty", () => {
    expect(window.Cart.read()).toEqual([]);
    expect(window.Cart.count()).toBe(0);
    expect(window.Cart.total()).toBe(0);
  });

  it("add item from product object", () => {
    const product = {
      ProductID: 1, Name: "Test", Price: 100, Category: "Thiết bị",
      ImageURL: null, StockQty: 10,
    };
    window.Cart.add(product, 2);
    const items = window.Cart.read();
    expect(items).toHaveLength(1);
    expect(items[0].product_id).toBe(1);
    expect(items[0].quantity).toBe(2);
    expect(window.Cart.count()).toBe(2);
    expect(window.Cart.total()).toBe(200);
  });

  it("add same product twice → accumulate quantity", () => {
    const product = { ProductID: 1, Name: "X", Price: 50, StockQty: 99 };
    window.Cart.add(product, 1);
    window.Cart.add(product, 3);
    expect(window.Cart.read()).toHaveLength(1);
    expect(window.Cart.read()[0].quantity).toBe(4);
  });
});

describe("Cart store — setQty / remove / clear", () => {
  beforeEach(() => {
    const product = { ProductID: 5, Name: "Y", Price: 30, StockQty: 50 };
    window.Cart.add(product, 5);
  });

  it("setQty updates", () => {
    window.Cart.setQty(5, 3);
    expect(window.Cart.read()[0].quantity).toBe(3);
  });

  it("setQty=0 removes item", () => {
    window.Cart.setQty(5, 0);
    expect(window.Cart.read()).toHaveLength(0);
  });

  it("setQty caps at stock", () => {
    window.Cart.setQty(5, 999);
    expect(window.Cart.read()[0].quantity).toBe(50);   // cap = StockQty
  });

  it("remove deletes item", () => {
    window.Cart.remove(5);
    expect(window.Cart.read()).toHaveLength(0);
  });

  it("clear empties cart", () => {
    window.Cart.clear();
    expect(window.Cart.read()).toEqual([]);
  });
});

describe("Cart store — badges sync", () => {
  it("syncBadges updates #cart-badge and #cart-count", () => {
    document.body.innerHTML =
      '<span id="cart-badge">0</span><span id="cart-count">0</span>';

    const product = { ProductID: 1, Name: "X", Price: 10, StockQty: 5 };
    window.Cart.add(product, 3);
    window.Cart.syncBadges();

    expect(document.getElementById("cart-badge").textContent).toBe("3");
    expect(document.getElementById("cart-count").textContent).toBe("3");
  });
});

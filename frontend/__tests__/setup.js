// Vitest setup — chạy trước mọi test file (Giai đoạn 6).
import { beforeEach, vi } from "vitest";

beforeEach(() => {
  // Clear localStorage trước mỗi test
  if (typeof localStorage !== "undefined") {
    localStorage.clear();
  }
  // Mặc định không có cart/user data
});

// Stub document.addEventListener trước khi modules attach DOMContentLoaded
// (jsdom đã có document, nên không cần thay đổi gì thêm)

// Mock global fetch — mỗi test override theo nhu cầu
global.fetch = vi.fn();

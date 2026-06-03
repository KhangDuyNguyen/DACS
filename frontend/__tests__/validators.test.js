/**
 * Vitest — Validators module (Giai đoạn 6).
 */
import { describe, it, expect, beforeAll } from "vitest";
import fs from "node:fs";
import path from "node:path";

// Load validators.js trong jsdom (script tag style)
beforeAll(() => {
  const src = fs.readFileSync(
    path.resolve(__dirname, "../js/validators.js"),
    "utf-8",
  );
  // Run trong context window
  const fn = new Function("window", src);
  fn(window);
});

describe("Validators.email", () => {
  it("accepts valid email", () => {
    expect(window.Validators.email("user@example.com")).toBeNull();
    expect(window.Validators.email("a.b+tag@domain.co.uk")).toBeNull();
  });

  it("rejects invalid email", () => {
    expect(window.Validators.email("not-email")).toBeTruthy();
    expect(window.Validators.email("missing@tld")).toBeTruthy();
    expect(window.Validators.email("@no-local.com")).toBeTruthy();
  });

  it("empty returns null (let required handle)", () => {
    expect(window.Validators.email("")).toBeNull();
    expect(window.Validators.email(null)).toBeNull();
  });
});

describe("Validators.password", () => {
  it("accepts strong password (8+ chars, upper/lower/digit/special)", () => {
    expect(window.Validators.password("Pass@1234")).toBeNull();
    expect(window.Validators.password("Strong#Pass99")).toBeNull();
  });

  it("rejects short password", () => {
    expect(window.Validators.password("Sh@1")).toMatch(/8 ký tự/);
  });

  it("rejects no uppercase", () => {
    expect(window.Validators.password("alllower@1")).toMatch(/HOA/);
  });

  it("rejects no special character", () => {
    expect(window.Validators.password("Password1")).toMatch(/đặc biệt/);
  });

  it("rejects no digit", () => {
    expect(window.Validators.password("NoDigits@Aa")).toMatch(/số/);
  });
});

describe("Validators.phone", () => {
  it("accepts Vietnamese phone", () => {
    expect(window.Validators.phone("0901234567")).toBeNull();
    expect(window.Validators.phone("01234567890")).toBeNull();
  });

  it("rejects invalid format", () => {
    expect(window.Validators.phone("123")).toBeTruthy();
    expect(window.Validators.phone("9123456789")).toBeTruthy();   // không có số 0 đầu
  });
});

describe("Validators.required", () => {
  it("rejects empty/whitespace", () => {
    expect(window.Validators.required("")).toBeTruthy();
    expect(window.Validators.required("   ")).toBeTruthy();
    expect(window.Validators.required(null)).toBeTruthy();
  });

  it("accepts non-empty", () => {
    expect(window.Validators.required("x")).toBeNull();
  });
});

describe("Validators.match", () => {
  it("returns null when values match", () => {
    expect(window.Validators.match("abc", "abc")).toBeNull();
  });

  it("returns msg when values differ", () => {
    expect(window.Validators.match("abc", "xyz")).toBe("Không khớp");
    expect(window.Validators.match("a", "b", "Tự custom")).toBe("Tự custom");
  });
});

describe("Validators.minLength", () => {
  it("checks length", () => {
    expect(window.Validators.minLength("abcde", 5)).toBeNull();
    expect(window.Validators.minLength("abc", 5)).toMatch(/ít nhất 5/);
  });
});

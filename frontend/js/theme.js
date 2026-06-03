/**
 * Theme — light/dark toggle (Giai đoạn 5).
 *
 * Default = dark. localStorage persist. prefers-color-scheme detection lần đầu.
 */
(function (global) {
  const STORAGE_KEY = "posefit_theme";

  function detectInitial() {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "light" || saved === "dark") return saved;
    // Fallback: respect OS preference
    if (typeof window !== "undefined" && window.matchMedia &&
        window.matchMedia("(prefers-color-scheme: light)").matches) {
      return "light";
    }
    return "dark";
  }

  function apply(theme) {
    const html = document.documentElement;
    if (theme === "light") {
      html.classList.add("light-theme");
    } else {
      html.classList.remove("light-theme");
    }
  }

  function current() {
    return document.documentElement.classList.contains("light-theme") ? "light" : "dark";
  }

  function set(theme) {
    apply(theme);
    localStorage.setItem(STORAGE_KEY, theme);
  }

  function toggle() {
    const next = current() === "light" ? "dark" : "light";
    set(next);
    return next;
  }

  function init() {
    apply(detectInitial());
  }

  // Init ngay khi script load — tránh flicker
  init();

  global.Theme = { current, set, toggle, init, detectInitial };
})(window);

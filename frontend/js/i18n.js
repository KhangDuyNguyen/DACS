/**
 * i18n — vi/en switcher (Giai đoạn 5 MVP).
 *
 * Auto-bind via attributes:
 *   <span data-i18n="dashboard.greeting"></span>
 *   <input placeholder data-i18n-placeholder="search.products" />
 *   <button title data-i18n-title="action.save" />
 *
 * Variables: {name} → fill từ object passed.
 *
 * Fallback nếu key không có: trả về text gốc trong DOM (giữ nguyên Vietnamese).
 */
(function (global) {
  const STORAGE_KEY = "posefit_lang";
  const DEFAULT_LANG = "vi";
  const SUPPORTED = ["vi", "en"];

  let _lang = localStorage.getItem(STORAGE_KEY) || DEFAULT_LANG;
  if (!SUPPORTED.includes(_lang)) _lang = DEFAULT_LANG;

  let _dict = {};

  async function loadLocale(lang) {
    try {
      const res = await fetch(`locales/${lang}.json`, { cache: "force-cache" });
      if (!res.ok) throw new Error("locale fetch fail");
      _dict = await res.json();
    } catch (e) {
      console.warn(`[i18n] cannot load ${lang}, fallback empty dict`);
      _dict = {};
    }
  }

  function lookup(key) {
    if (!key) return null;
    const path = key.split(".");
    let v = _dict;
    for (const seg of path) {
      if (v && typeof v === "object" && seg in v) v = v[seg];
      else return null;
    }
    return typeof v === "string" ? v : null;
  }

  function interpolate(s, vars) {
    if (!vars) return s;
    return s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
  }

  function t(key, vars) {
    const found = lookup(key);
    return found != null ? interpolate(found, vars) : null;  // null → caller fallback
  }

  // Apply to all elements with data-i18n*
  function applyDom(root = document) {
    root.querySelectorAll("[data-i18n]").forEach(el => {
      const key = el.getAttribute("data-i18n");
      const v = lookup(key);
      if (v != null) el.textContent = v;
    });
    root.querySelectorAll("[data-i18n-placeholder]").forEach(el => {
      const key = el.getAttribute("data-i18n-placeholder");
      const v = lookup(key);
      if (v != null) el.setAttribute("placeholder", v);
    });
    root.querySelectorAll("[data-i18n-title]").forEach(el => {
      const key = el.getAttribute("data-i18n-title");
      const v = lookup(key);
      if (v != null) el.setAttribute("title", v);
    });
    root.querySelectorAll("[data-i18n-aria-label]").forEach(el => {
      const key = el.getAttribute("data-i18n-aria-label");
      const v = lookup(key);
      if (v != null) el.setAttribute("aria-label", v);
    });
  }

  async function setLang(lang) {
    if (!SUPPORTED.includes(lang)) lang = DEFAULT_LANG;
    _lang = lang;
    localStorage.setItem(STORAGE_KEY, lang);
    document.documentElement.setAttribute("lang", lang);
    await loadLocale(lang);
    applyDom();
  }

  async function init() {
    document.documentElement.setAttribute("lang", _lang);
    await loadLocale(_lang);
    applyDom();
  }

  // Auto-init khi DOM ready
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { init(); });
  } else {
    init();
  }

  global.I18n = {
    t,
    setLang,
    init,
    applyDom,
    current: () => _lang,
    supported: () => SUPPORTED.slice(),
  };
})(window);

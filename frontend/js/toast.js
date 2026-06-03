/**
 * Toast — module thông báo độc lập (Giai đoạn 5).
 *
 * 4 levels: success | error | warn | info
 * Auto-dismiss 4s, click để dismiss sớm. Stack tối đa 3.
 *
 * API:
 *   Toast.success(msg, opts)
 *   Toast.error(msg, opts)
 *   Toast.warn(msg, opts)
 *   Toast.info(msg, opts)
 *   Toast.show(msg, level, opts)
 */
(function (global) {
  const MAX_STACK = 3;
  const DEFAULT_DURATION = 4000;

  const ICON = {
    success: "fa-circle-check",
    error:   "fa-circle-exclamation",
    warn:    "fa-triangle-exclamation",
    info:    "fa-circle-info",
  };

  function ensureContainer() {
    let c = document.getElementById("toast-container");
    if (!c) {
      c = document.createElement("div");
      c.id = "toast-container";
      c.className = "toast-container";
      c.setAttribute("aria-live", "polite");
      c.setAttribute("aria-atomic", "true");
      document.body.appendChild(c);
    }
    return c;
  }

  function dismissOldest() {
    const c = ensureContainer();
    if (c.children.length >= MAX_STACK) {
      const first = c.firstElementChild;
      if (first) {
        first.classList.add("toast-out");
        setTimeout(() => first.remove(), 250);
      }
    }
  }

  function show(msg, level = "info", opts = {}) {
    if (!msg) return;
    const c = ensureContainer();
    dismissOldest();

    const el = document.createElement("div");
    el.className = `toast toast-${level}`;
    el.setAttribute("role", level === "error" ? "alert" : "status");
    el.innerHTML = `
      <i class="fas ${ICON[level] || ICON.info}"></i>
      <span class="toast-msg">${escape(msg)}</span>
      <button class="toast-close" aria-label="Đóng">&times;</button>
    `;

    const close = () => {
      el.classList.add("toast-out");
      setTimeout(() => el.remove(), 250);
    };
    el.querySelector(".toast-close").addEventListener("click", close);
    el.addEventListener("click", (e) => {
      if (!e.target.classList.contains("toast-close")) close();
    });

    c.appendChild(el);
    requestAnimationFrame(() => el.classList.add("toast-in"));

    const duration = opts.duration || DEFAULT_DURATION;
    if (duration > 0) setTimeout(close, duration);

    return el;
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;"
    }[c]));
  }

  global.Toast = {
    show,
    success: (m, o) => show(m, "success", o),
    error:   (m, o) => show(m, "error",   o),
    warn:    (m, o) => show(m, "warn",    o),
    info:    (m, o) => show(m, "info",    o),
  };

  // Backward compat: redirect UI.toast nếu đã có
  if (global.UI && typeof global.UI.toast === "function") {
    const _original = global.UI.toast;
    global.UI.toast = function(msg, level, opts) {
      // Map "success"/"error"/"warn"/... → đúng level. Default info.
      const l = ["success", "error", "warn", "info"].includes(level) ? level : "info";
      return show(msg, l, opts);
    };
  }
})(window);

/**
 * UI helpers: toast, modal, money format, loading skeletons.
 */
(function (global) {
  // ---------- Toast ----------
  let toastContainer;
  function ensureToastContainer() {
    if (toastContainer) return toastContainer;
    toastContainer = document.createElement("div");
    toastContainer.className = "toast-container";
    document.body.appendChild(toastContainer);
    return toastContainer;
  }

  function toast(msg, type = "success", ms = 3000) {
    const el = document.createElement("div");
    el.className = "toast" + (type === "error" ? " toast-error" : type === "warn" ? " toast-warn" : "");
    el.textContent = msg;
    ensureToastContainer().appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity 0.3s";
      setTimeout(() => el.remove(), 300);
    }, ms);
  }

  // ---------- Modal ----------
  function openModal(html, opts = {}) {
    const backdrop = document.createElement("div");
    backdrop.className = "modal-backdrop";
    backdrop.innerHTML = `<div class="modal" role="dialog">${html}</div>`;
    document.body.appendChild(backdrop);
    document.body.style.overflow = "hidden";
    const close = () => { backdrop.remove(); document.body.style.overflow = ""; };
    backdrop.addEventListener("click", (e) => { if (e.target === backdrop && opts.closeOnBackdrop !== false) close(); });
    backdrop.querySelectorAll("[data-close]").forEach(b => b.addEventListener("click", close));
    if (opts.onMount) opts.onMount(backdrop.querySelector(".modal"), close);
    return close;
  }

  // ---------- Money / number ----------
  function money(n) {
    if (n === null || n === undefined || isNaN(n)) return "0₫";
    return Number(n).toLocaleString("vi-VN") + "₫";
  }

  function shortDate(s) {
    if (!s) return "";
    const d = new Date(s);
    if (isNaN(d.getTime())) return s;
    return d.toLocaleDateString("vi-VN") + " " + d.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
  }

  function dayLabel(s) {
    if (!s) return "";
    const d = new Date(s);
    if (isNaN(d.getTime())) return s;
    return d.toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" });
  }

  // ---------- Skeletons ----------
  function skeletonCards(n = 6) {
    return Array.from({ length: n }, () => `<div class="skeleton skeleton-card"></div>`).join("");
  }

  function skeletonRows(n = 5, cols = 4) {
    return Array.from({ length: n }, () =>
      `<tr>${Array.from({ length: cols }, () => `<td><div class="skeleton skeleton-text"></div></td>`).join("")}</tr>`
    ).join("");
  }

  // ---------- Star rating ----------
  function stars(level) {
    const n = Math.max(0, Math.min(5, parseInt(level) || 0));
    return '<span style="color:var(--color-warning)">' + "★".repeat(n) + '</span>' +
           '<span style="color:var(--color-border)">' + "★".repeat(5 - n) + '</span>';
  }

  // ---------- Mobile sidebar toggle ----------
  function bindMobileSidebar(btnSel = ".mobile-menu-btn", sidebarSel = ".sidebar") {
    const btn = document.querySelector(btnSel);
    const sb  = document.querySelector(sidebarSel);
    if (!btn || !sb) return;
    btn.addEventListener("click", () => sb.classList.toggle("open"));
    document.addEventListener("click", (e) => {
      if (window.innerWidth > 768) return;
      if (!sb.contains(e.target) && !btn.contains(e.target)) sb.classList.remove("open");
    });
  }

  global.UI = { toast, openModal, money, shortDate, dayLabel, skeletonCards, skeletonRows, stars, bindMobileSidebar };
})(window);

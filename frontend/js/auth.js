/**
 * Auth helpers — đọc/ghi user info từ localStorage, bảo vệ trang.
 */
(function (global) {
  const KEY_TOKEN = "posefit_token";
  const KEY_USER  = "posefit_user";

  function setSession(token, user) {
    localStorage.setItem(KEY_TOKEN, token);
    localStorage.setItem(KEY_USER, JSON.stringify(user || {}));
  }
  function getUser() {
    try { return JSON.parse(localStorage.getItem(KEY_USER) || "null"); } catch { return null; }
  }
  function isLoggedIn() { return !!localStorage.getItem(KEY_TOKEN); }
  function logout() {
    localStorage.removeItem(KEY_TOKEN);
    localStorage.removeItem(KEY_USER);
    location.href = "index.html";
  }

  function requireLogin() {
    if (!isLoggedIn()) {
      UI && UI.toast("Vui lòng đăng nhập trước", "warn");
      setTimeout(() => location.href = "index.html", 800);
      return false;
    }
    return true;
  }

  function requireAdmin() {
    if (!requireLogin()) return false;
    const u = getUser();
    if (!u || u.role !== "Admin") {
      UI && UI.toast("Chỉ Admin được truy cập", "error");
      setTimeout(() => location.href = "../index.html", 800);
      return false;
    }
    return true;
  }

  global.Auth = { setSession, getUser, isLoggedIn, logout, requireLogin, requireAdmin };
})(window);

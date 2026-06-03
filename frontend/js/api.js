/**
 * PoseFit API wrapper.
 * Tất cả call backend đều phải đi qua đây — không gọi fetch trực tiếp ở page script.
 */
(function (global) {
  const DEFAULT_BASE = "http://localhost:8000";

  // Cho phép override qua localStorage hoặc <meta name="api-base">
  function resolveBase() {
    const stored = localStorage.getItem("posefit_api_base");
    if (stored) return stored;
    const meta = document.querySelector('meta[name="api-base"]');
    if (meta && meta.content) return meta.content;
    return DEFAULT_BASE;
  }

  const API_BASE = resolveBase();

  function getToken() { return localStorage.getItem("posefit_token") || ""; }

  async function request(path, opts = {}) {
    const url = API_BASE + path;
    const headers = Object.assign(
      { "Content-Type": "application/json" },
      opts.headers || {}
    );
    const token = getToken();
    if (token) {
      headers["Authorization"] = "Bearer " + token;
      // x-token fallback đã bị BỎ ở Giai đoạn 1 (security). Backend chỉ accept
      // Authorization header hoặc cookie httpOnly `posefit_token`.
    }

    const init = {
      method: opts.method || "GET",
      headers,
      // include để cookie httpOnly (set sau login) được gửi kèm tự động.
      // Backend CORS đã có allow_credentials=True.
      credentials: "include",
    };
    if (opts.body !== undefined && opts.body !== null) {
      init.body = typeof opts.body === "string" ? opts.body : JSON.stringify(opts.body);
    }

    let res;
    try {
      res = await fetch(url, init);
    } catch (e) {
      throw new ApiError(0, "Không thể kết nối API. Hãy chắc chắn backend đang chạy tại " + API_BASE);
    }

    let data = null;
    try { data = await res.json(); } catch (_) { /* no body */ }

    if (!res.ok) {
      const msg = (data && data.message) || `Lỗi ${res.status}`;
      throw new ApiError(res.status, msg, data);
    }
    return data;
  }

  class ApiError extends Error {
    constructor(status, message, body) {
      super(message);
      this.status = status; this.body = body;
    }
  }

  global.PoseFitAPI = {
    base: API_BASE,
    ApiError,
    getToken,
    setToken: (t) => localStorage.setItem("posefit_token", t),
    clearToken: () => localStorage.removeItem("posefit_token"),

    // Auth
    register:        (payload) => request("/api/auth/register",        { method: "POST", body: payload }),
    login:           (payload) => request("/api/auth/login",           { method: "POST", body: payload }),
    logout:          ()        => request("/api/auth/logout",          { method: "POST" }),

    // Forgot password — 2-step (Giai đoạn 1)
    forgotPasswordRequest: (payload) =>
      request("/api/auth/forgot-password/request", { method: "POST", body: payload }),
    forgotPasswordVerify:  (payload) =>
      request("/api/auth/forgot-password/verify",  { method: "POST", body: payload }),
    // Legacy 1-step (chỉ dùng khi backend bật POSEFIT_LEGACY_FORGOT=1)
    forgotPassword:        (payload) =>
      request("/api/auth/forgot-password",         { method: "POST", body: payload }),

    changePassword:  (payload) => request("/api/auth/change-password", { method: "POST", body: payload }),
    updateProfile:   (payload) => request("/api/auth/profile",         { method: "PUT",  body: payload }),
    me:              ()        => request("/api/auth/me"),

    // Exercises
    exercises:    (params) => request("/api/exercises" + qs(params)),
    exercise:     (id)     => request("/api/exercises/" + id),

    // Sessions
    createSession:  (s)        => request("/api/sessions", { method: "POST", body: s }),
    sessionHistory: (uid, p)   => request("/api/sessions/" + uid + qs(p)),

    // Progress
    progress:    (uid, days)  => request("/api/progress/" + uid + qs({ days })),
    saveProgress:(uid, body)  => request("/api/progress/" + uid, { method: "POST", body }),

    // Pose
    analyze:     (frame, exercise, state) =>
      request("/api/pose/analyze", { method: "POST", body: { frame, exercise, state } }),
    poseExercises:    () => request("/api/pose/exercises"),
    poseWsToken:      () => request("/api/pose/ws-token"),
    poseWsUrl:        (token, exercise) =>
      (API_BASE.replace(/^http/, "ws") + "/api/pose/ws"
        + "?token=" + encodeURIComponent(token)
        + "&exercise=" + encodeURIComponent(exercise || "squat")),

    // Plans (Giai đoạn 4)
    listPlans:        ()      => request("/api/plans"),
    planDetail:       (id)    => request("/api/plans/" + id),
    myPlan:           ()      => request("/api/plans/me"),
    enrollPlan:       (id)    => request("/api/plans/" + id + "/enroll", { method: "POST" }),
    advancePlanDay:   ()      => request("/api/plans/me/advance",        { method: "POST" }),

    // Cart server-side (Giai đoạn 5)
    cartGet:          ()        => request("/api/cart"),
    cartSync:         (items)   => request("/api/cart/sync", { method: "POST", body: { items } }),
    cartSetQty:       (pid, q)  => request("/api/cart/" + pid, { method: "PUT", body: { quantity: q } }),
    cartRemove:       (pid)     => request("/api/cart/" + pid, { method: "DELETE" }),
    cartClear:        ()        => request("/api/cart",        { method: "DELETE" }),

    // Wishlist (Giai đoạn 5 — bổ sung từ G3)
    wishlistList:     ()        => request("/api/wishlist"),
    wishlistAdd:      (pid)     => request("/api/wishlist/" + pid, { method: "POST" }),
    wishlistRemove:   (pid)     => request("/api/wishlist/" + pid, { method: "DELETE" }),

    // Reviews (Giai đoạn 5 — bổ sung từ G3)
    reviewsForProduct: (pid, page = 1) =>
      request("/api/products/" + pid + "/reviews" + qs({ page })),
    reviewCreate:     (pid, payload) =>
      request("/api/products/" + pid + "/reviews", { method: "POST", body: payload }),

    // Coupon (Giai đoạn 5 — bổ sung từ G3)
    couponValidate:   (code, subtotal) =>
      request("/api/coupons/validate", { method: "POST", body: { code, subtotal } }),

    // Products
    products:  (params) => request("/api/products" + qs(params)),
    product:   (id)     => request("/api/products/" + id),

    // Orders
    createOrder:  (o)   => request("/api/orders", { method: "POST", body: o }),
    orders:       (uid) => request("/api/orders/" + uid),

    // Admin
    adminStats:        ()        => request("/api/admin/stats"),
    adminOrders:       (status)  => request("/api/admin/orders" + qs({ status })),
    adminUpdateOrder:  (id, s)   => request("/api/admin/orders/" + id, { method: "PUT", body: { status: s } }),
    adminCreateProd:   (p)       => request("/api/admin/products", { method: "POST", body: p }),
    adminUpdateProd:   (id, p)   => request("/api/admin/products/" + id, { method: "PUT", body: p }),
    adminDeleteProd:   (id)      => request("/api/admin/products/" + id, { method: "DELETE" }),
  };

  function qs(obj) {
    if (!obj) return "";
    const parts = [];
    Object.keys(obj).forEach((k) => {
      if (obj[k] !== undefined && obj[k] !== null && obj[k] !== "") {
        parts.push(encodeURIComponent(k) + "=" + encodeURIComponent(obj[k]));
      }
    });
    return parts.length ? "?" + parts.join("&") : "";
  }
})(window);

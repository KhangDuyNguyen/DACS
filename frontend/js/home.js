/**
 * Home page logic — login/register/forgot-password modal, redirect khi đã login.
 */
(function () {
  // Nếu đã login → đổi nút thành avatar + Dashboard link
  function refreshAuthArea() {
    const area = document.getElementById("auth-buttons");
    if (!area) return;
    const u = Auth.getUser();
    if (Auth.isLoggedIn() && u) {
      const dashUrl = u.role === "Admin" ? "admin/index.html" : "dashboard.html";
      const avatar = window.Img ? Img.avatar(u.full_name || u.username, 36, { avatarUrl: u.avatar_url }) : "";
      area.innerHTML = `
        <a class="btn btn-ghost" href="${dashUrl}">Dashboard</a>
        <a class="user-pill" href="profile.html" title="Hồ sơ">
          ${avatar}
        </a>
        <button class="btn btn-secondary" id="btn-logout">Đăng xuất</button>
      `;
      document.getElementById("btn-logout").addEventListener("click", Auth.logout);
    } else {
      document.getElementById("btn-login").addEventListener("click", () => openAuthModal("login"));
      document.getElementById("btn-register").addEventListener("click", () => openAuthModal("register"));
    }
  }

  // ---------------------------------------------------------------------------
  // Login / Register modal
  // ---------------------------------------------------------------------------
  function openAuthModal(tab) {
    UI.openModal(authModalHtml(tab), {
      onMount(modal, close) {
        modal.classList.add("auth-modal");
        bindAuthForm(modal, close);
      }
    });
  }

  function authModalHtml(tab) {
    return `
      <button class="modal-close" data-close>&times;</button>
      <h2>Chào mừng đến PoseFit</h2>
      <p class="text-muted mb-2">Tập luyện thông minh với AI</p>
      <div class="auth-tabs">
        <button class="tab ${tab === 'login' ? 'active' : ''}" data-tab="login">Đăng nhập</button>
        <button class="tab ${tab === 'register' ? 'active' : ''}" data-tab="register">Đăng ký</button>
      </div>
      <form id="auth-form" novalidate>
        <div class="form-group reg-only ${tab === 'login' ? 'hidden' : ''}">
          <label class="label">Tên đăng nhập</label>
          <input class="input" name="username" autocomplete="username" />
          <div class="form-error" data-err="username"></div>
        </div>
        <div class="form-group reg-only ${tab === 'login' ? 'hidden' : ''}">
          <label class="label">Họ và tên</label>
          <input class="input" name="full_name" autocomplete="name" />
        </div>
        <div class="form-group">
          <label class="label">Email</label>
          <input class="input" name="email" type="email" autocomplete="email" />
          <div class="form-error" data-err="email"></div>
        </div>
        <div class="form-group">
          <label class="label">Mật khẩu</label>
          <input class="input" name="password" type="password" autocomplete="current-password" />
          <div class="form-error" data-err="password"></div>
        </div>
        <div class="auth-extras login-only ${tab === 'register' ? 'hidden' : ''}">
          <a href="#" class="auth-link" id="forgot-link">Quên mật khẩu?</a>
        </div>
        <button type="submit" class="btn btn-primary btn-block btn-lg">
          <span class="btn-label">${tab === 'login' ? 'Đăng nhập' : 'Tạo tài khoản'}</span>
        </button>
      </form>
    `;
  }

  function bindAuthForm(modal, close) {
    let mode = modal.querySelector(".tab.active").dataset.tab;

    modal.querySelectorAll(".tab").forEach(tabBtn => {
      tabBtn.addEventListener("click", () => {
        mode = tabBtn.dataset.tab;
        modal.querySelectorAll(".tab").forEach(t => t.classList.toggle("active", t === tabBtn));
        modal.querySelectorAll(".reg-only").forEach(el => el.classList.toggle("hidden", mode === "login"));
        modal.querySelectorAll(".login-only").forEach(el => el.classList.toggle("hidden", mode === "register"));
        modal.querySelector(".btn-label").textContent = mode === "login" ? "Đăng nhập" : "Tạo tài khoản";
        modal.querySelectorAll(".form-error").forEach(el => el.textContent = "");
      });
    });

    // Forgot password link
    const forgotLink = modal.querySelector("#forgot-link");
    if (forgotLink) {
      forgotLink.addEventListener("click", (e) => {
        e.preventDefault();
        const currentEmail = modal.querySelector("input[name=email]").value || "";
        close();
        setTimeout(() => openForgotPasswordModal(currentEmail), 200);
      });
    }

    const form = modal.querySelector("#auth-form");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      modal.querySelectorAll(".form-error").forEach(el => el.textContent = "");
      const data = Object.fromEntries(new FormData(form));
      const submitBtn = form.querySelector("button[type=submit]");
      const origLabel = submitBtn.querySelector(".btn-label").textContent;
      submitBtn.disabled = true;
      submitBtn.querySelector(".btn-label").innerHTML = '<span class="spinner"></span> Đang xử lý...';

      try {
        let res;
        if (mode === "login") {
          if (!data.email)    return showErr("email", "Vui lòng nhập email");
          if (!data.password) return showErr("password", "Vui lòng nhập mật khẩu");
          res = await PoseFitAPI.login({ email: data.email, password: data.password });
        } else {
          if (!data.username || data.username.length < 3) return showErr("username", "Username >= 3 ký tự");
          if (!data.email)                                 return showErr("email", "Vui lòng nhập email");
          if (!data.password || data.password.length < 6)  return showErr("password", "Mật khẩu >= 6 ký tự");
          if (data.password.match(/^[a-zA-Z]+$/) || data.password.match(/^\d+$/))
            return showErr("password", "Mật khẩu cần cả chữ và số");
          res = await PoseFitAPI.register({
            username: data.username, email: data.email,
            password: data.password, full_name: data.full_name || data.username,
          });
        }
        Auth.setSession(res.data.token, res.data.user);
        UI.toast(mode === "login" ? "Đăng nhập thành công" : "Đăng ký thành công", "success");

        // Giai đoạn 5 — sync cart sau khi login (best-effort, không block redirect)
        if (window.Cart && Cart.syncOnLogin) {
          try { Cart.syncOnLogin(); } catch (_) {}
        }

        close();
        setTimeout(() => location.href = res.data.user.role === "Admin" ? "admin/index.html" : "dashboard.html", 600);
      } catch (err) {
        const msg = err.message || "Có lỗi xảy ra";
        if (msg.toLowerCase().includes("email")) showErr("email", msg);
        else if (msg.toLowerCase().includes("mật khẩu") || msg.toLowerCase().includes("password")) showErr("password", msg);
        else if (msg.toLowerCase().includes("username")) showErr("username", msg);
        else UI.toast(msg, "error");
      } finally {
        submitBtn.disabled = false;
        submitBtn.querySelector(".btn-label").textContent = origLabel;
      }
    });

    function showErr(field, msg) {
      const el = modal.querySelector(`[data-err="${field}"]`);
      if (el) el.textContent = msg;
      const submitBtn = form.querySelector("button[type=submit]");
      submitBtn.disabled = false;
      submitBtn.querySelector(".btn-label").textContent = mode === "login" ? "Đăng nhập" : "Tạo tài khoản";
    }
  }

  // ---------------------------------------------------------------------------
  // Forgot password modal
  // ---------------------------------------------------------------------------
  function openForgotPasswordModal(prefillEmail) {
    UI.openModal(forgotModalHtml(prefillEmail || ""), {
      onMount(modal, close) {
        modal.classList.add("auth-modal");
        bindForgotForm(modal, close);
      }
    });
  }

  function forgotModalHtml(prefillEmail) {
    // Bước 1: nhập email → backend gửi OTP
    return `
      <button class="modal-close" data-close>&times;</button>
      <h2>Quên mật khẩu?</h2>
      <p class="text-muted mb-3">Nhập email tài khoản — chúng tôi sẽ gửi mã xác thực 6 chữ số (OTP) để đặt lại mật khẩu.</p>
      <form id="forgot-request-form" novalidate>
        <div class="form-group">
          <label class="label">Email</label>
          <input class="input" name="email" type="email" value="${prefillEmail}" autocomplete="email" required />
          <div class="form-error" data-err="email"></div>
        </div>
        <button type="submit" class="btn btn-primary btn-block btn-lg">
          <span class="btn-label"><i class="fas fa-paper-plane"></i> Gửi mã OTP</span>
        </button>
        <p class="text-center mt-2">
          <a href="#" class="auth-link" id="back-to-login">← Quay lại đăng nhập</a>
        </p>
      </form>
    `;
  }

  function forgotVerifyModalHtml(email, devOtp) {
    // Bước 2: nhập OTP + new_password
    const devNote = devOtp
      ? `<div class="form-info" style="background:rgba(255,179,71,0.08);border:1px solid rgba(255,179,71,0.3);
              padding:10px 12px;border-radius:8px;margin-bottom:14px;font-size:0.85rem">
            <i class="fas fa-flask"></i> <b>Dev mode</b> — OTP của bạn:
            <code style="font-size:1.1rem;letter-spacing:3px;color:#FFB347">${devOtp}</code>
            <div class="text-muted" style="font-size:0.75rem;margin-top:4px">
              (Production sẽ KHÔNG hiện trực tiếp — OTP gửi qua email thật)
            </div>
          </div>`
      : `<p class="text-muted mb-3" style="font-size:0.88rem">
          Đã gửi OTP đến <b>${escapeHtml(email)}</b>. Vui lòng kiểm tra hộp thư và nhập mã 6 chữ số dưới đây.
        </p>`;

    return `
      <button class="modal-close" data-close>&times;</button>
      <h2>Xác thực OTP</h2>
      ${devNote}
      <form id="forgot-verify-form" novalidate>
        <input type="hidden" name="email" value="${escapeHtml(email)}" />
        <div class="form-group">
          <label class="label">Mã OTP (6 chữ số)</label>
          <input class="input" name="otp" type="text" inputmode="numeric" maxlength="6"
                 pattern="\\d{6}" autocomplete="one-time-code" required
                 style="font-size:1.4rem;letter-spacing:8px;text-align:center;font-variant-numeric:tabular-nums" />
          <div class="form-error" data-err="otp"></div>
        </div>
        <div class="form-group">
          <label class="label">Mật khẩu mới <small class="text-muted">(>=8 ký tự, có HOA + thường + số + đặc biệt)</small></label>
          <input class="input" name="new_password" type="password" autocomplete="new-password" minlength="8" required />
          <div class="form-error" data-err="new_password"></div>
        </div>
        <div class="form-group">
          <label class="label">Xác nhận mật khẩu mới</label>
          <input class="input" name="confirm" type="password" autocomplete="new-password" minlength="8" required />
          <div class="form-error" data-err="confirm"></div>
        </div>
        <button type="submit" class="btn btn-primary btn-block btn-lg">
          <span class="btn-label"><i class="fas fa-check"></i> Xác nhận đặt lại mật khẩu</span>
        </button>
        <p class="text-center mt-2">
          <a href="#" class="auth-link" id="resend-otp">Gửi lại mã OTP</a>
          ·
          <a href="#" class="auth-link" id="back-to-login">Quay lại đăng nhập</a>
        </p>
      </form>
    `;
  }

  function bindForgotForm(modal, close) {
    modal.querySelector("#back-to-login").addEventListener("click", (e) => {
      e.preventDefault();
      close();
      setTimeout(() => openAuthModal("login"), 200);
    });

    const form = modal.querySelector("#forgot-request-form");
    if (!form) return;  // nếu đã ở bước 2 (verify) thì bind khác
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      modal.querySelectorAll(".form-error").forEach(el => el.textContent = "");
      const data = Object.fromEntries(new FormData(form));
      const submitBtn = form.querySelector("button[type=submit]");
      const origLabel = submitBtn.querySelector(".btn-label").innerHTML;

      if (!data.email) return showErr(modal, "email", "Vui lòng nhập email");

      submitBtn.disabled = true;
      submitBtn.querySelector(".btn-label").innerHTML = '<span class="spinner"></span> Đang gửi...';

      try {
        const r = await PoseFitAPI.forgotPasswordRequest({ email: data.email });
        // Trong dev mode backend trả OTP trong response.data.dev_otp
        const devOtp = r && r.data && r.data.dev_otp;
        UI.toast("Đã gửi OTP — kiểm tra email của bạn", "success");
        close();
        setTimeout(() => openForgotVerifyModal(data.email, devOtp), 250);
      } catch (err) {
        const msg = err.message || "Có lỗi xảy ra";
        if (err.status === 429) {
          UI.toast("Quá nhiều request — chờ 1 giờ rồi thử lại", "error");
        } else if (msg.toLowerCase().includes("email")) {
          showErr(modal, "email", msg);
        } else {
          UI.toast(msg, "error");
        }
      } finally {
        submitBtn.disabled = false;
        submitBtn.querySelector(".btn-label").innerHTML = origLabel;
      }
    });
  }

  function openForgotVerifyModal(email, devOtp) {
    UI.openModal(forgotVerifyModalHtml(email, devOtp), {
      onMount(modal, close) {
        modal.classList.add("auth-modal");
        bindForgotVerifyForm(modal, close, email);
      }
    });
  }

  function bindForgotVerifyForm(modal, close, email) {
    modal.querySelector("#back-to-login").addEventListener("click", (e) => {
      e.preventDefault();
      close();
      setTimeout(() => openAuthModal("login"), 200);
    });

    modal.querySelector("#resend-otp").addEventListener("click", async (e) => {
      e.preventDefault();
      try {
        const r = await PoseFitAPI.forgotPasswordRequest({ email });
        const devOtp = r && r.data && r.data.dev_otp;
        UI.toast("Đã gửi lại OTP", "success");
        close();
        setTimeout(() => openForgotVerifyModal(email, devOtp), 250);
      } catch (err) {
        UI.toast(err.message || "Có lỗi xảy ra", "error");
      }
    });

    const form = modal.querySelector("#forgot-verify-form");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      modal.querySelectorAll(".form-error").forEach(el => el.textContent = "");
      const data = Object.fromEntries(new FormData(form));
      const submitBtn = form.querySelector("button[type=submit]");
      const origLabel = submitBtn.querySelector(".btn-label").innerHTML;

      if (!/^\d{6}$/.test(data.otp))
        return showErr(modal, "otp", "OTP phải đúng 6 chữ số");
      if (!data.new_password || data.new_password.length < 8)
        return showErr(modal, "new_password", "Mật khẩu mới phải >= 8 ký tự");
      if (data.new_password !== data.confirm)
        return showErr(modal, "confirm", "Mật khẩu xác nhận không khớp");

      submitBtn.disabled = true;
      submitBtn.querySelector(".btn-label").innerHTML = '<span class="spinner"></span> Đang xác nhận...';

      try {
        await PoseFitAPI.forgotPasswordVerify({
          email: data.email, otp: data.otp, new_password: data.new_password,
        });
        UI.toast("Đặt lại mật khẩu thành công — đăng nhập lại nhé", "success");
        close();
        setTimeout(() => openAuthModal("login"), 400);
      } catch (err) {
        const msg = err.message || "Có lỗi xảy ra";
        if (msg.toLowerCase().includes("otp")) showErr(modal, "otp", msg);
        else if (msg.toLowerCase().includes("mật khẩu") || msg.toLowerCase().includes("password"))
          showErr(modal, "new_password", msg);
        else UI.toast(msg, "error");
      } finally {
        submitBtn.disabled = false;
        submitBtn.querySelector(".btn-label").innerHTML = origLabel;
      }
    });
  }

  function showErr(modal, field, msg) {
    const el = modal.querySelector(`[data-err="${field}"]`);
    if (el) el.textContent = msg;
  }

  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;"
    }[c]));
  }

  // ---------------------------------------------------------------------------
  // DOM ready
  // ---------------------------------------------------------------------------
  document.addEventListener("DOMContentLoaded", () => {
    refreshAuthArea();

    // Render hero SVG illustration
    const heroIllu = document.getElementById("hero-illustration");
    if (heroIllu && window.Img) heroIllu.innerHTML = Img.heroIllustration();

    const heroBtn = document.getElementById("hero-start");
    if (heroBtn) {
      heroBtn.addEventListener("click", () => {
        if (Auth.isLoggedIn()) location.href = "workout.html";
        else openAuthModal("register");
      });
    }
    // CTA "Xem demo Dashboard" trên section preview
    const previewBtn = document.getElementById("preview-cta");
    if (previewBtn) {
      previewBtn.addEventListener("click", () => {
        if (Auth.isLoggedIn()) location.href = "dashboard.html";
        else openAuthModal("register");
      });
    }

    // Auto-open auth modal nếu URL có ?action=login (sau redirect từ checkout guest)
    const params = new URLSearchParams(location.search);
    if (params.get("action") === "login") openAuthModal("login");
    else if (params.get("action") === "register") openAuthModal("register");

    // Load featured products vào shop preview
    loadFeaturedProducts();

    // Render avatars cho review cards
    renderReviewAvatars();

    // Mobile drawer
    setupMobileDrawer();
    renderDrawerAuth();
  });

  // ---------------------------------------------------------------------------
  // Mobile drawer toggle + close behaviors
  // ---------------------------------------------------------------------------
  function setupMobileDrawer() {
    const toggle   = document.getElementById("nav-toggle");
    const drawer   = document.getElementById("mobile-drawer");
    const backdrop = document.getElementById("drawer-backdrop");
    const closeBtn = document.getElementById("drawer-close");
    if (!toggle || !drawer) return;

    const open = () => {
      drawer.classList.add("active");
      backdrop.classList.add("active");
      toggle.classList.add("active");
      toggle.setAttribute("aria-expanded", "true");
      drawer.setAttribute("aria-hidden", "false");
      document.body.style.overflow = "hidden";
    };
    const close = () => {
      drawer.classList.remove("active");
      backdrop.classList.remove("active");
      toggle.classList.remove("active");
      toggle.setAttribute("aria-expanded", "false");
      drawer.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
    };

    toggle.addEventListener("click", () => {
      drawer.classList.contains("active") ? close() : open();
    });
    if (closeBtn) closeBtn.addEventListener("click", close);
    if (backdrop) backdrop.addEventListener("click", close);

    // Close khi click vào link trong drawer
    drawer.querySelectorAll(".mdrawer-nav a").forEach(a => {
      a.addEventListener("click", close);
    });

    // Close khi nhấn ESC
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && drawer.classList.contains("active")) close();
    });

    // Close khi resize lên desktop
    window.addEventListener("resize", () => {
      if (window.innerWidth > 768 && drawer.classList.contains("active")) close();
    });
  }

  // ---------------------------------------------------------------------------
  // Render auth area trong drawer (login/register cho guest, profile/logout cho user)
  // ---------------------------------------------------------------------------
  function renderDrawerAuth() {
    const wrap = document.getElementById("mdrawer-auth");
    if (!wrap) return;
    const u = Auth.getUser();
    if (Auth.isLoggedIn() && u) {
      const dashUrl = u.role === "Admin" ? "admin/index.html" : "dashboard.html";
      const avatar = window.Img ? Img.avatar(u.full_name || u.username, 40, { avatarUrl: u.avatar_url }) : "";
      wrap.innerHTML = `
        <div class="mdrawer-user-card">
          ${avatar}
          <div>
            <strong>${escape(u.full_name || u.username)}</strong>
            <span>${u.role === "Admin" ? "Admin" : "User"}</span>
          </div>
        </div>
        <a class="btn btn-primary btn-block" href="${dashUrl}">
          <i class="fas fa-gauge-high"></i> Dashboard
        </a>
        <a class="btn btn-secondary btn-block" href="profile.html">
          <i class="fas fa-user"></i> Hồ sơ
        </a>
        <button class="btn btn-ghost btn-block" id="mdrawer-logout">
          <i class="fas fa-sign-out-alt"></i> Đăng xuất
        </button>
      `;
      const lo = document.getElementById("mdrawer-logout");
      if (lo) lo.addEventListener("click", Auth.logout);
    } else {
      wrap.innerHTML = `
        <button class="btn btn-secondary btn-block" id="mdrawer-login">
          <i class="fas fa-sign-in-alt"></i> Đăng nhập
        </button>
        <button class="btn btn-primary btn-block" id="mdrawer-register">
          <i class="fas fa-user-plus"></i> Đăng ký
        </button>
      `;
      const li = document.getElementById("mdrawer-login");
      const re = document.getElementById("mdrawer-register");
      if (li) li.addEventListener("click", () => {
        document.getElementById("mobile-drawer").classList.remove("active");
        document.getElementById("drawer-backdrop").classList.remove("active");
        document.getElementById("nav-toggle").classList.remove("active");
        document.body.style.overflow = "";
        openAuthModal("login");
      });
      if (re) re.addEventListener("click", () => {
        document.getElementById("mobile-drawer").classList.remove("active");
        document.getElementById("drawer-backdrop").classList.remove("active");
        document.getElementById("nav-toggle").classList.remove("active");
        document.body.style.overflow = "";
        openAuthModal("register");
      });
    }
  }

  // ---------------------------------------------------------------------------
  // Featured products on landing page (4 products)
  // ---------------------------------------------------------------------------
  async function loadFeaturedProducts() {
    const grid = document.getElementById("shop-preview-grid");
    if (!grid) return;
    try {
      const res = await PoseFitAPI.products({ size: 4, sort: "newest" });
      const items = (res.data && res.data.items) || [];
      if (!items.length) {
        grid.innerHTML = '<div class="text-center text-muted" style="grid-column:1/-1;padding:40px">Chưa có sản phẩm nào</div>';
        return;
      }
      grid.innerHTML = items.map(p => {
        const sale = p.OriginalPrice && p.OriginalPrice > p.Price;
        const pct  = sale ? Math.round((1 - p.Price / p.OriginalPrice) * 100) : 0;
        const stockOut = (p.StockQty || 0) <= 0;
        const thumb = window.Img ? Img.productImg(p.Category, p.Name) : "";
        return `
          <article class="spc" data-pid="${p.ProductID}">
            ${sale ? `<span class="spc-sale-tag">-${pct}%</span>` : ""}
            <a href="shop.html" class="spc-thumb">${thumb}</a>
            <div class="spc-body">
              <span class="spc-cat">${escape(p.Category)}</span>
              <h3 class="spc-name">${escape(p.Name)}</h3>
              <div class="spc-price-row">
                <span class="spc-price">${UI.money(p.Price)}</span>
                ${sale ? `<span class="spc-original">${UI.money(p.OriginalPrice)}</span>` : ""}
              </div>
              <button class="spc-cta" data-add="${p.ProductID}" ${stockOut ? "disabled" : ""}>
                <i class="fas fa-cart-plus"></i> ${stockOut ? "Hết hàng" : "Thêm vào giỏ"}
              </button>
            </div>
          </article>
        `;
      }).join("");

      // Bind add-to-cart
      grid.querySelectorAll("[data-add]").forEach(btn => {
        btn.addEventListener("click", (e) => {
          e.preventDefault();
          const pid = parseInt(btn.dataset.add);
          const product = items.find(i => i.ProductID === pid);
          if (!product || !window.Cart) return;
          Cart.add(product, 1);
          UI.toast(`Đã thêm "${product.Name}" vào giỏ`);
        });
      });
    } catch (e) {
      grid.innerHTML = `<div class="text-center text-muted" style="grid-column:1/-1;padding:40px">
        Không tải được sản phẩm: ${escape(e.message)}<br>
        <small>Kiểm tra backend đang chạy chưa.</small>
      </div>`;
    }
  }

  // ---------------------------------------------------------------------------
  // Render gradient avatars cho review cards (data-name → initials)
  // ---------------------------------------------------------------------------
  function renderReviewAvatars() {
    document.querySelectorAll(".review-avatar[data-name]").forEach(el => {
      const name = el.dataset.name || "?";
      if (window.Img && Img.avatarColors && Img.getInitials) {
        const [from, to] = Img.avatarColors(name);
        el.style.background = `linear-gradient(135deg, ${from}, ${to})`;
        el.textContent = Img.getInitials(name);
      } else {
        el.textContent = name.charAt(0).toUpperCase();
        el.style.background = "linear-gradient(135deg, #00D46A, #06A85B)";
      }
    });
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;"
    }[c]));
  }
})();

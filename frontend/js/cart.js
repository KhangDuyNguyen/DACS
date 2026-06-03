/**
 * Cart page — list items, qty edit, checkout.
 */
(function () {
  // Cart cũng là public — guest có thể xem giỏ + sửa số lượng + xoá
  // Nhưng checkout sẽ yêu cầu login (createOrder cần JWT)
  const SHIPPING_FEE = 30000;

  // Giai đoạn 5 — coupon state
  let _coupon = null;   // {code, discount_amount, discount_percent} | null

  document.addEventListener("DOMContentLoaded", () => {
    UI.bindMobileSidebar();
    adaptSidebarForGuest();

    const nav = document.getElementById("nav-logout");
    if (nav) nav.addEventListener("click", e => {
      e.preventDefault();
      if (Auth.isLoggedIn()) Auth.logout();
      else location.href = "index.html";
    });

    const u = Auth.getUser();
    if (u && u.full_name) document.querySelector("[name=customer_name]").value = u.full_name;

    document.getElementById("checkout-form").addEventListener("submit", checkout);

    // Giai đoạn 5 — coupon handlers
    const applyBtn = document.getElementById("coupon-apply-btn");
    if (applyBtn) applyBtn.addEventListener("click", applyCoupon);
    const removeBtn = document.getElementById("coupon-remove-btn");
    if (removeBtn) removeBtn.addEventListener("click", clearCoupon);

    render();
  });

  // -------------------------------------------------------------------------
  // Coupon UI handlers (Giai đoạn 5)
  // -------------------------------------------------------------------------
  async function applyCoupon() {
    const input = document.getElementById("coupon-input");
    const code = (input.value || "").trim().toUpperCase();
    if (!code) return;

    if (!Auth.isLoggedIn()) {
      (window.Toast || UI).warn ? Toast.warn("Đăng nhập để dùng mã giảm giá") :
        UI.toast("Đăng nhập để dùng mã giảm giá", "warn");
      return;
    }

    const subtotal = Cart.total();
    if (subtotal === 0) {
      (window.Toast ? Toast.warn : (m) => UI.toast(m, "warn"))("Giỏ hàng đang trống");
      return;
    }

    try {
      const r = await PoseFitAPI.couponValidate(code, subtotal);
      _coupon = r.data;
      (window.Toast ? Toast.success : (m) => UI.toast(m, "success"))(
        `Đã áp dụng ${_coupon.code} — giảm ${UI.money(_coupon.discount_amount)}`,
      );
      render();
    } catch (e) {
      (window.Toast ? Toast.error : (m) => UI.toast(m, "error"))(e.message);
    }
  }

  function clearCoupon() {
    _coupon = null;
    const input = document.getElementById("coupon-input");
    if (input) input.value = "";
    render();
  }

  // Adapt sidebar: ẩn dashboard/profile, đổi logout → login
  function adaptSidebarForGuest() {
    if (Auth.isLoggedIn()) return;
    document.querySelectorAll('.sidebar-link[href="dashboard.html"], .sidebar-link[href="profile.html"]')
      .forEach(a => a.style.display = "none");
    const logoutLink = document.getElementById("nav-logout");
    if (logoutLink) {
      logoutLink.innerHTML = '<i class="fas fa-sign-in-alt"></i> Đăng nhập';
      logoutLink.href = "index.html";
    }
  }

  function render() {
    const items = Cart.read();
    const wrap = document.getElementById("cart-items");

    if (items.length === 0) {
      wrap.innerHTML = Img.emptyState("cart");
      updateSummary(0);
      document.getElementById("checkout-btn").disabled = true;
      return;
    }

    wrap.innerHTML = items.map(it => `
      <div class="cart-row" data-pid="${it.product_id}">
        <div class="ci-img">${Img.productImg(it.category || "Thiết bị", it.name)}</div>
        <div>
          <div class="ci-name">${escape(it.name)}</div>
          <div class="ci-price">${UI.money(it.price)}</div>
        </div>
        <div class="ci-qty">
          <button data-act="dec">−</button>
          <input type="number" min="1" max="${it.stock || 999}" value="${it.quantity}" />
          <button data-act="inc">+</button>
        </div>
        <button class="ci-remove" data-act="rm" title="Xóa"><i class="fas fa-trash"></i></button>
      </div>
    `).join("");

    wrap.querySelectorAll(".cart-row").forEach(row => {
      const pid = parseInt(row.dataset.pid);
      const input = row.querySelector("input");
      row.querySelector("[data-act=inc]").addEventListener("click", () => {
        input.value = parseInt(input.value) + 1;
        Cart.setQty(pid, parseInt(input.value));
        render();
      });
      row.querySelector("[data-act=dec]").addEventListener("click", () => {
        input.value = Math.max(1, parseInt(input.value) - 1);
        Cart.setQty(pid, parseInt(input.value));
        render();
      });
      input.addEventListener("change", () => {
        const v = parseInt(input.value) || 1;
        Cart.setQty(pid, v); render();
      });
      row.querySelector("[data-act=rm]").addEventListener("click", () => {
        Cart.remove(pid); render(); UI.toast("Đã xóa");
      });
    });

    updateSummary(Cart.total());
    document.getElementById("checkout-btn").disabled = false;
  }

  function updateSummary(sub) {
    const discount = _coupon ? _coupon.discount_amount : 0;
    const total = sub > 0 ? Math.max(0, sub - discount) + SHIPPING_FEE : 0;
    document.getElementById("sum-sub").textContent = UI.money(sub);
    document.getElementById("sum-total").textContent = UI.money(total);

    // Giai đoạn 5 — coupon UI state
    const couponRow = document.getElementById("coupon-row");
    const applied = document.getElementById("coupon-applied");
    const discountRow = document.getElementById("sum-discount-row");

    if (_coupon && discount > 0) {
      if (couponRow) couponRow.style.display = "none";
      if (applied) {
        applied.style.display = "flex";
        document.getElementById("coupon-code-label").textContent = _coupon.code;
        document.getElementById("coupon-discount-label").textContent = UI.money(discount);
      }
      if (discountRow) {
        discountRow.style.display = "";
        document.getElementById("sum-discount").textContent = "-" + UI.money(discount);
      }
    } else {
      if (couponRow) couponRow.style.display = "";
      if (applied) applied.style.display = "none";
      if (discountRow) discountRow.style.display = "none";
    }
  }

  async function checkout(e) {
    e.preventDefault();
    const items = Cart.read();
    if (items.length === 0) return UI.toast("Giỏ hàng trống", "warn");

    // Guest checkout chưa hỗ trợ — yêu cầu login để hoàn tất
    if (!Auth.isLoggedIn()) {
      UI.openModal(`
        <h2 style="text-align:center"><i class="fas fa-lock text-accent"></i> Cần đăng nhập</h2>
        <p class="text-center text-muted mt-2" style="line-height:1.6">
          Để hoàn tất đơn hàng, bạn cần có tài khoản.<br>
          Giỏ hàng của bạn sẽ <strong>vẫn được giữ</strong> sau khi đăng nhập.
        </p>
        <div class="mt-3 flex gap-2" style="flex-direction:column">
          <a href="index.html?action=login&next=cart.html" class="btn btn-primary btn-block btn-lg">
            <i class="fas fa-sign-in-alt"></i> Đăng nhập / Đăng ký
          </a>
          <button class="btn btn-secondary btn-block" onclick="UI.closeModal&&UI.closeModal()">Để sau</button>
        </div>
      `);
      return;
    }

    const fd = new FormData(e.target);
    const payload = {
      items: items.map(i => ({ product_id: i.product_id, quantity: i.quantity })),
      shipping_address: fd.get("shipping_address"),
      customer_name: fd.get("customer_name"),
      customer_phone: fd.get("customer_phone"),
      payment_method: fd.get("payment_method") || "COD",
      notes: fd.get("notes"),
      // Giai đoạn 5 — pass coupon nếu user đã apply
      coupon_code: _coupon ? _coupon.code : null,
    };
    const btn = document.getElementById("checkout-btn");
    btn.disabled = true;
    const orig = btn.innerHTML;
    btn.innerHTML = '<span class="spinner"></span> Đang xử lý...';

    try {
      const res = await PoseFitAPI.createOrder(payload);
      Cart.clear();
      UI.openModal(`
        <h2 style="text-align:center;color:var(--color-accent)"><i class="fas fa-check-circle"></i> Đặt hàng thành công!</h2>
        <p class="text-center text-muted mt-1">Mã đơn: <strong>#${res.data.order_id}</strong></p>
        <p class="text-center mt-2">Tổng cộng: <strong class="text-accent">${UI.money(res.data.total + SHIPPING_FEE)}</strong></p>
        <p class="text-center text-muted mt-2">Chúng tôi sẽ liên hệ sớm để xác nhận đơn hàng.</p>
        <div class="mt-3 flex gap-2" style="flex-direction:column">
          <a href="dashboard.html" class="btn btn-primary btn-block">Về Dashboard</a>
          <a href="shop.html" class="btn btn-secondary btn-block">Mua tiếp</a>
        </div>
      `, { closeOnBackdrop: false });
      render();
    } catch (err) {
      UI.toast(err.message, "error");
    } finally {
      btn.disabled = false;
      btn.innerHTML = orig;
    }
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));
  }
})();

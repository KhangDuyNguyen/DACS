/**
 * Admin panel — overview, products CRUD, orders management.
 */
(function () {
  if (!Auth.requireAdmin()) return;
  const u = Auth.getUser();
  let allProducts = [];
  let revenueChart = null;

  document.addEventListener("DOMContentLoaded", () => {
    UI.bindMobileSidebar();
    document.getElementById("nav-logout").addEventListener("click", e => { e.preventDefault(); Auth.logout(); });
    document.getElementById("admin-name").textContent = u.full_name || u.username;

    // Tab navigation
    document.querySelectorAll(".sidebar-link[data-tab]").forEach(link => {
      link.addEventListener("click", (e) => {
        e.preventDefault();
        switchTab(link.dataset.tab);
        document.querySelectorAll(".sidebar-link[data-tab]").forEach(l => l.classList.toggle("active", l === link));
      });
    });

    // Products tab
    document.getElementById("btn-new-product").addEventListener("click", () => openProductModal());
    let pd; document.getElementById("prod-search").addEventListener("input", e => {
      clearTimeout(pd);
      pd = setTimeout(() => renderProducts(filterProducts(e.target.value)), 200);
    });

    // Orders tab
    document.querySelectorAll("#tab-orders [data-status]").forEach(chip => {
      chip.addEventListener("click", () => {
        document.querySelectorAll("#tab-orders [data-status]").forEach(c => c.classList.toggle("active", c === chip));
        loadOrders(chip.dataset.status);
      });
    });

    loadOverview();
  });

  function switchTab(tab) {
    document.querySelectorAll(".admin-tab").forEach(t => t.classList.add("hidden"));
    document.getElementById("tab-" + tab).classList.remove("hidden");
    document.getElementById("page-title").textContent = ({overview:"Tổng quan",products:"Sản phẩm",orders:"Đơn hàng"})[tab];
    document.getElementById("page-sub").textContent =
      ({overview:"Tóm tắt hoạt động 7 ngày qua",products:"Quản lý sản phẩm trong shop",orders:"Đơn hàng từ khách"})[tab];
    if (tab === "products" && allProducts.length === 0) loadProducts();
    if (tab === "orders") loadOrders("");
  }

  // ---------- OVERVIEW ----------
  async function loadOverview() {
    try {
      const r = await PoseFitAPI.adminStats();
      const s = r.data;
      document.getElementById("admin-stats").innerHTML = `
        <div class="stat-card"><div class="stat-icon"><i class="fas fa-users"></i></div>
          <span class="stat-label">Người dùng</span><div class="stat-value">${s.total_users}</div>
          <div class="stat-trend">+${s.new_users} mới</div></div>
        <div class="stat-card blue"><div class="stat-icon"><i class="fas fa-receipt"></i></div>
          <span class="stat-label">Đơn hàng</span><div class="stat-value">${s.total_orders}</div>
          <div class="stat-trend">+${s.new_orders} tuần này</div></div>
        <div class="stat-card warn"><div class="stat-icon"><i class="fas fa-coins"></i></div>
          <span class="stat-label">Doanh thu 7 ngày</span><div class="stat-value">${UI.money(s.total_revenue)}</div>
          <div class="stat-trend">Đã trừ đơn cancel</div></div>
        <div class="stat-card danger"><div class="stat-icon"><i class="fas fa-box"></i></div>
          <span class="stat-label">Sản phẩm</span><div class="stat-value">${s.total_products}</div>
          <div class="stat-trend">Đang bán</div></div>
      `;
      renderRevenueChart(s.revenue_daily || []);
      renderRecentOrders(s.recent_orders || []);
    } catch (e) {
      UI.toast("Lỗi tải stats: " + e.message, "error");
    }
  }

  function renderRevenueChart(daily) {
    const today = new Date();
    const labels = [], values = [];
    for (let i = 6; i >= 0; i--) {
      const d = new Date(today); d.setDate(today.getDate() - i);
      const ds = d.toISOString().slice(0, 10);
      labels.push(d.toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" }));
      const found = daily.find(x => (x.d || "").startsWith(ds));
      values.push(found ? Math.round(found.revenue || 0) : 0);
    }
    if (revenueChart) revenueChart.destroy();
    revenueChart = new Chart(document.getElementById("chart-revenue"), {
      type: "line",
      data: { labels, datasets: [{
        label: "Doanh thu", data: values,
        borderColor: "#00D46A", backgroundColor: "rgba(0,212,106,0.18)",
        tension: 0.35, fill: true, borderWidth: 3, pointRadius: 4,
      }]},
      options: {
        responsive: true,
        plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => UI.money(c.parsed.y) } } },
        scales: {
          x: { ticks: { color: "#5A7A9A" }, grid: { color: "rgba(255,255,255,0.05)" } },
          y: { beginAtZero: true, ticks: { color: "#5A7A9A", callback: v => UI.money(v) }, grid: { color: "rgba(255,255,255,0.05)" } },
        },
      },
    });
  }

  function renderRecentOrders(rows) {
    const tb = document.getElementById("recent-orders-body");
    if (!rows.length) { tb.innerHTML = `<tr><td colspan="5" class="text-muted text-center">Chưa có đơn hàng</td></tr>`; return; }
    tb.innerHTML = rows.map(o => `
      <tr><td>#${o.OrderID}</td><td>${escape(o.Username || "?")}</td>
      <td>${UI.money(o.TotalAmount)}</td>
      <td><span class="status-badge st-${o.Status}">${o.Status}</span></td>
      <td class="text-muted">${UI.shortDate(o.CreatedAt)}</td></tr>
    `).join("");
  }

  // ---------- PRODUCTS ----------
  async function loadProducts() {
    try {
      const r = await PoseFitAPI.products({ size: 100 });
      allProducts = r.data.items || [];
      renderProducts(allProducts);
    } catch (e) { UI.toast(e.message, "error"); }
  }

  function filterProducts(q) {
    if (!q) return allProducts;
    const qq = q.toLowerCase();
    return allProducts.filter(p =>
      p.Name.toLowerCase().includes(qq) || p.Category.toLowerCase().includes(qq));
  }

  function renderProducts(items) {
    const tb = document.getElementById("products-body");
    if (!items.length) { tb.innerHTML = `<tr><td colspan="6" class="text-muted text-center">Không có</td></tr>`; return; }
    tb.innerHTML = items.map(p => `
      <tr data-id="${p.ProductID}">
        <td>#${p.ProductID}</td>
        <td><div class="flex items-center gap-1">
          <img class="product-thumb" src="${p.ImageURL || ''}" onerror="this.style.background='var(--color-surface-2)';this.removeAttribute('src')" />
          ${escape(p.Name)}
        </div></td>
        <td><span class="badge badge-blue">${escape(p.Category)}</span></td>
        <td>${UI.money(p.Price)}</td>
        <td>${p.StockQty <= 0 ? '<span class="text-danger">Hết</span>' : p.StockQty}</td>
        <td><div class="row-actions">
          <button class="btn btn-secondary btn-sm" data-act="edit"><i class="fas fa-edit"></i></button>
          <button class="btn btn-danger btn-sm" data-act="del"><i class="fas fa-trash"></i></button>
        </div></td>
      </tr>
    `).join("");

    tb.querySelectorAll("tr").forEach(tr => {
      const id = parseInt(tr.dataset.id);
      tr.querySelector("[data-act=edit]").addEventListener("click", () => {
        const p = allProducts.find(x => x.ProductID === id);
        openProductModal(p);
      });
      tr.querySelector("[data-act=del]").addEventListener("click", async () => {
        if (!confirm("Xóa (ẩn) sản phẩm này?")) return;
        try {
          await PoseFitAPI.adminDeleteProd(id);
          UI.toast("Đã xóa");
          loadProducts();
        } catch (e) { UI.toast(e.message, "error"); }
      });
    });
  }

  function openProductModal(p) {
    const isEdit = !!p;
    p = p || {};
    UI.openModal(`
      <button class="modal-close" data-close>&times;</button>
      <h2>${isEdit ? "Sửa sản phẩm" : "Sản phẩm mới"}</h2>
      <form id="product-form" class="product-form mt-2">
        <img class="preview" id="img-preview" src="${p.ImageURL || ''}" onerror="this.removeAttribute('src')" />
        <div class="form-group">
          <label class="label">Tên *</label>
          <input class="input" name="name" required value="${escape(p.Name || '')}" />
        </div>
        <div class="form-row">
          <div class="form-group">
            <label class="label">Danh mục *</label>
            <select class="select" name="category" required>
              <option value="Thực phẩm" ${p.Category === 'Thực phẩm' ? 'selected' : ''}>Thực phẩm</option>
              <option value="Thiết bị"  ${p.Category === 'Thiết bị'  ? 'selected' : ''}>Thiết bị</option>
            </select>
          </div>
          <div class="form-group">
            <label class="label">Tồn kho *</label>
            <input class="input" name="stock_qty" type="number" min="0" required value="${p.StockQty ?? 0}" />
          </div>
        </div>
        <div class="form-row">
          <div class="form-group">
            <label class="label">Giá bán *</label>
            <input class="input" name="price" type="number" min="0" required value="${p.Price || 0}" />
          </div>
          <div class="form-group">
            <label class="label">Giá gốc</label>
            <input class="input" name="original_price" type="number" min="0" value="${p.OriginalPrice || ''}" />
          </div>
        </div>
        <div class="form-group">
          <label class="label">Ảnh URL</label>
          <input class="input" name="image_url" type="url" value="${escape(p.ImageURL || '')}" />
        </div>
        <div class="form-group">
          <label class="label">Mô tả</label>
          <textarea class="textarea" name="description">${escape(p.Description || '')}</textarea>
        </div>
        <button type="submit" class="btn btn-primary btn-block btn-lg">
          ${isEdit ? "Cập nhật" : "Tạo sản phẩm"}
        </button>
      </form>
    `, { onMount: (modal, close) => {
      const img = modal.querySelector("#img-preview");
      modal.querySelector("[name=image_url]").addEventListener("input", e => {
        img.src = e.target.value;
      });
      modal.querySelector("#product-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const payload = {
          name: fd.get("name"), category: fd.get("category"),
          price: parseFloat(fd.get("price")),
          original_price: fd.get("original_price") ? parseFloat(fd.get("original_price")) : null,
          stock_qty: parseInt(fd.get("stock_qty")),
          image_url: fd.get("image_url"), description: fd.get("description"),
        };
        try {
          if (isEdit) await PoseFitAPI.adminUpdateProd(p.ProductID, payload);
          else        await PoseFitAPI.adminCreateProd(payload);
          UI.toast(isEdit ? "Đã cập nhật" : "Đã tạo");
          close(); loadProducts();
        } catch (err) { UI.toast(err.message, "error"); }
      });
    }});
  }

  // ---------- ORDERS ----------
  async function loadOrders(status) {
    const tb = document.getElementById("orders-body");
    tb.innerHTML = UI.skeletonRows(5, 7);
    try {
      const r = await PoseFitAPI.adminOrders(status);
      const items = r.data || [];
      if (!items.length) { tb.innerHTML = `<tr><td colspan="7" class="text-muted text-center">Không có đơn</td></tr>`; return; }
      tb.innerHTML = items.map(o => `
        <tr data-id="${o.OrderID}">
          <td>#${o.OrderID}</td>
          <td>${escape(o.Username || o.CustomerName || '?')}</td>
          <td>${escape(o.CustomerPhone || '—')}</td>
          <td>${UI.money(o.TotalAmount)}</td>
          <td>
            <select class="select status-select" data-id="${o.OrderID}" style="padding:6px 10px;font-size:0.85rem">
              ${["Pending","Confirmed","Shipped","Delivered","Cancelled"].map(s =>
                `<option ${s === o.Status ? "selected" : ""}>${s}</option>`).join("")}
            </select>
          </td>
          <td class="text-muted">${UI.shortDate(o.CreatedAt)}</td>
          <td><span class="status-badge st-${o.Status}">${o.Status}</span></td>
        </tr>
      `).join("");
      tb.querySelectorAll(".status-select").forEach(sel => {
        sel.addEventListener("change", async () => {
          try {
            await PoseFitAPI.adminUpdateOrder(parseInt(sel.dataset.id), sel.value);
            UI.toast("Đã cập nhật");
            loadOrders(status);
          } catch (e) { UI.toast(e.message, "error"); }
        });
      });
    } catch (e) { UI.toast(e.message, "error"); }
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));
  }
})();

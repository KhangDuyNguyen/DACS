/**
 * Shop page — list products, filter, sort, add to cart.
 *
 * Giai đoạn 5:
 *   - Heart icon ❤️ trên mỗi card → wishlist toggle
 *   - Click card → ProductDetail.open() (modal với reviews + form viết review)
 *   - Search autocomplete dropdown (client-side filter, debounce 300ms)
 */
(function () {
  // Shop là public — không cần đăng nhập để duyệt + thêm vào giỏ.

  const grid = () => document.getElementById("product-grid");
  const state = { category: "all", search: "", sort: "newest" };
  let _allItems = [];   // cache cho autocomplete

  document.addEventListener("DOMContentLoaded", () => {
    UI.bindMobileSidebar();
    adaptSidebarForGuest();
    setupSidebarTools();

    const nav = document.getElementById("nav-logout");
    if (nav) nav.addEventListener("click", e => {
      e.preventDefault();
      if (Auth.isLoggedIn()) Auth.logout();
      else location.href = "index.html";
    });

    document.querySelectorAll(".filter-chip").forEach(c => {
      c.addEventListener("click", () => {
        document.querySelectorAll(".filter-chip").forEach(x => x.classList.toggle("active", x === c));
        state.category = c.dataset.cat;
        load();
      });
    });

    setupSearch();
    document.getElementById("sort-select").addEventListener("change", e => {
      state.sort = e.target.value; load();
    });

    Cart.syncBadges();
    load();
  });

  // ---------------------------------------------------------------------------
  // Search autocomplete (Giai đoạn 5)
  // ---------------------------------------------------------------------------
  function setupSearch() {
    const input = document.getElementById("search-input");
    if (!input) return;

    // Wrap input trong .search-suggest-wrap để position dropdown
    const parent = input.parentElement;
    if (!parent.classList.contains("search-suggest-wrap")) {
      const wrap = document.createElement("div");
      wrap.className = "search-suggest-wrap";
      parent.insertBefore(wrap, input);
      wrap.appendChild(input);
      const drop = document.createElement("div");
      drop.className = "search-suggest";
      drop.id = "search-suggest";
      wrap.appendChild(drop);
    }

    let sd;
    input.addEventListener("input", e => {
      clearTimeout(sd);
      sd = setTimeout(() => {
        state.search = e.target.value.trim();
        load();
        renderSuggest(state.search);
      }, 300);
    });

    input.addEventListener("focus", () => renderSuggest(input.value.trim()));
    document.addEventListener("click", (e) => {
      if (!e.target.closest(".search-suggest-wrap")) {
        const drop = document.getElementById("search-suggest");
        if (drop) drop.classList.remove("open");
      }
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        const drop = document.getElementById("search-suggest");
        if (drop) drop.classList.remove("open");
      }
    });
  }

  function renderSuggest(query) {
    const drop = document.getElementById("search-suggest");
    if (!drop) return;
    if (!query || query.length < 2) {
      drop.classList.remove("open");
      return;
    }
    const q = query.toLowerCase();
    const matches = _allItems
      .filter(p => p.Name.toLowerCase().includes(q))
      .slice(0, 5);

    if (!matches.length) {
      drop.classList.remove("open");
      return;
    }
    drop.innerHTML = matches.map(p => `
      <div class="search-suggest-item" data-pid="${p.ProductID}">
        <div class="ssi-thumb">${Img.productImg(p.Category, p.Name)}</div>
        <div class="ssi-info">
          <div class="ssi-name">${escape(p.Name)}</div>
          <div class="ssi-cat">${escape(p.Category)}</div>
        </div>
        <div class="ssi-price">${UI.money(p.Price)}</div>
      </div>
    `).join("");
    drop.classList.add("open");

    drop.querySelectorAll(".search-suggest-item").forEach(item => {
      item.addEventListener("click", () => {
        const pid = parseInt(item.dataset.pid);
        if (window.ProductDetail) ProductDetail.open(pid);
        drop.classList.remove("open");
      });
    });
  }

  // ---------------------------------------------------------------------------
  // Load + render products
  // ---------------------------------------------------------------------------
  async function load() {
    grid().innerHTML = UI.skeletonCards(8);
    try {
      const res = await PoseFitAPI.products({
        category: state.category, search: state.search, sort: state.sort, page: 1, size: 50
      });
      _allItems = res.data.items || [];
      await render(_allItems);
    } catch (e) {
      grid().innerHTML = `<div class="text-center text-muted" style="grid-column:1/-1;padding:40px">${escape(e.message)}</div>`;
    }
  }

  async function render(items) {
    if (!items.length) {
      grid().innerHTML = `<div style="grid-column:1/-1">${Img.emptyState("search", { sub: "Không có sản phẩm phù hợp — thử reset filter" })}</div>`;
      return;
    }

    // Lazy preload wishlist IDs (1 fetch nếu logged in)
    if (window.Wishlist) await Wishlist.ensureLoaded();

    grid().innerHTML = items.map(p => {
      const stockOut = (p.StockQty || 0) <= 0;
      const sale = p.OriginalPrice && p.OriginalPrice > p.Price;
      const pct = sale ? Math.round((1 - p.Price / p.OriginalPrice) * 100) : 0;
      return `
        <article class="product-card" data-id="${p.ProductID}">
          ${stockOut ? '<span class="out-of-stock">Hết hàng</span>' : ''}
          ${sale && !stockOut ? `<span class="sale-tag">-${pct}%</span>` : ''}
          <button class="wishlist-icon" data-wish="${p.ProductID}" title="Yêu thích" aria-label="Thêm/bỏ yêu thích">
            <i class="far fa-heart"></i>
          </button>
          <div class="pr-thumb" data-detail="${p.ProductID}" role="button" tabindex="0">
            ${Img.productImg(p.Category, p.Name)}
          </div>
          <div class="pr-body">
            <div class="pr-cat">${escape(p.Category)}</div>
            <div class="pr-name" data-detail="${p.ProductID}" role="button" tabindex="0">${escape(p.Name)}</div>
            <div>
              <span class="pr-price">${UI.money(p.Price)}</span>
              ${sale ? `<span class="pr-original">${UI.money(p.OriginalPrice)}</span>` : ''}
            </div>
            <button class="pr-cta" data-add="${p.ProductID}" ${stockOut ? 'disabled' : ''}>
              <i class="fas fa-cart-plus"></i> ${stockOut ? 'Hết hàng' : 'Thêm vào giỏ'}
            </button>
          </div>
        </article>
      `;
    }).join("");

    // Attach handlers
    grid().querySelectorAll("[data-add]").forEach(btn => {
      btn.addEventListener("click", e => {
        e.stopPropagation();
        const pid = parseInt(btn.dataset.add);
        const product = items.find(i => i.ProductID === pid);
        if (product) {
          Cart.add(product, 1);
          Toast.success(`Đã thêm "${product.Name}" vào giỏ`);
        }
      });
    });

    // Wishlist toggle + paint state
    grid().querySelectorAll("[data-wish]").forEach(async btn => {
      const pid = parseInt(btn.dataset.wish);
      if (window.Wishlist && await Wishlist.has(pid)) {
        btn.classList.add("active");
        btn.querySelector("i").className = "fas fa-heart";
      }
      btn.addEventListener("click", async e => {
        e.stopPropagation();
        const isOn = btn.classList.contains("active");
        if (isOn) {
          await Wishlist.remove(pid);
          btn.classList.remove("active");
          btn.querySelector("i").className = "far fa-heart";
        } else {
          const ok = await Wishlist.add(pid);
          if (ok) {
            btn.classList.add("active");
            btn.querySelector("i").className = "fas fa-heart";
          }
        }
      });
    });

    // Click product image / name → open detail modal
    grid().querySelectorAll("[data-detail]").forEach(el => {
      el.addEventListener("click", () => {
        const pid = parseInt(el.dataset.detail);
        if (window.ProductDetail) ProductDetail.open(pid);
      });
      el.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          el.click();
        }
      });
    });
  }

  // ---------------------------------------------------------------------------
  // Sidebar tools (theme + lang)
  // ---------------------------------------------------------------------------
  function setupSidebarTools() {
    const tt = document.getElementById("theme-toggle");
    if (tt && window.Theme) {
      const refresh = () => {
        tt.innerHTML = Theme.current() === "light"
          ? '<i class="fas fa-sun"></i>'
          : '<i class="fas fa-moon"></i>';
      };
      tt.addEventListener("click", () => { Theme.toggle(); refresh(); });
      refresh();
    }
    const lt = document.getElementById("lang-toggle");
    if (lt && window.I18n) {
      const refresh = () => { lt.textContent = I18n.current().toUpperCase(); };
      lt.addEventListener("click", async () => {
        await I18n.setLang(I18n.current() === "vi" ? "en" : "vi");
        refresh();
      });
      refresh();
    }
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));
  }

  function adaptSidebarForGuest() {
    if (Auth.isLoggedIn()) return;
    document.querySelectorAll('.sidebar-link[href="dashboard.html"], .sidebar-link[href="profile.html"], .sidebar-link[href="wishlist.html"]')
      .forEach(a => a.style.display = "none");
    const logoutLink = document.getElementById("nav-logout");
    if (logoutLink) {
      logoutLink.innerHTML = '<i class="fas fa-sign-in-alt"></i> Đăng nhập';
      logoutLink.href = "index.html";
    }
  }
})();

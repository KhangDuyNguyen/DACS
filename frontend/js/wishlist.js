/**
 * Wishlist page — list user's saved products.
 */
(function () {
  if (!Auth.requireLogin()) return;

  const $ = (id) => document.getElementById(id);

  document.addEventListener("DOMContentLoaded", async () => {
    UI.bindMobileSidebar();
    setupSidebarTools();
    $("nav-logout").addEventListener("click", e => {
      e.preventDefault(); Auth.logout();
    });
    Cart.syncBadges();
    await load();
  });

  async function load() {
    const grid = $("wishlist-grid");
    try {
      const r = await PoseFitAPI.wishlistList();
      const items = (r.data && r.data.items) || [];
      if (!items.length) {
        grid.innerHTML = (window.Img && Img.emptyState)
          ? `<div style="grid-column:1/-1">${Img.emptyState("cart", {
              title: "Chưa có sản phẩm yêu thích",
              sub: "Click ❤️ trên Shop để thêm sản phẩm",
              cta: { label: "Đến Shop", href: "shop.html", icon: "fa-shopping-bag" },
            })}</div>`
          : `<p class="text-muted text-center" style="grid-column:1/-1;padding:40px">
              Chưa có sản phẩm nào. <a href="shop.html">Đến Shop</a>
            </p>`;
        return;
      }

      grid.innerHTML = items.map(p => {
        const stockOut = (p.StockQty || 0) <= 0;
        const sale = p.OriginalPrice && p.OriginalPrice > p.Price;
        const pct = sale ? Math.round((1 - p.Price / p.OriginalPrice) * 100) : 0;
        const thumb = window.Img ? Img.productImg(p.Category, p.Name) : "";
        return `
          <article class="product-card" data-id="${p.ProductID}">
            ${stockOut ? '<span class="out-of-stock">Hết hàng</span>' : ''}
            ${sale && !stockOut ? `<span class="sale-tag">-${pct}%</span>` : ''}
            <button class="wishlist-icon active" data-pid="${p.ProductID}" title="Bỏ yêu thích" aria-label="Bỏ yêu thích">
              <i class="fas fa-heart"></i>
            </button>
            <div class="pr-thumb">${thumb}</div>
            <div class="pr-body">
              <div class="pr-cat">${escape(p.Category)}</div>
              <div class="pr-name">${escape(p.Name)}</div>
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

      // Bind heart buttons (remove)
      grid.querySelectorAll(".wishlist-icon").forEach(btn => {
        btn.addEventListener("click", async (e) => {
          e.stopPropagation();
          const pid = parseInt(btn.dataset.pid);
          await Wishlist.remove(pid);
          load();
        });
      });

      // Bind add-to-cart
      grid.querySelectorAll("[data-add]").forEach(btn => {
        btn.addEventListener("click", () => {
          const pid = parseInt(btn.dataset.add);
          const product = items.find(i => i.ProductID === pid);
          if (product) {
            Cart.add(product, 1);
            Toast.success(`Đã thêm "${product.Name}" vào giỏ`);
          }
        });
      });
    } catch (e) {
      grid.innerHTML = `<p class="text-muted text-center" style="grid-column:1/-1;padding:40px">${escape(e.message)}</p>`;
    }
  }

  function setupSidebarTools() {
    const tt = document.getElementById("theme-toggle");
    if (tt && window.Theme) {
      const refresh = () => {
        const cur = Theme.current();
        tt.innerHTML = cur === "light"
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
        const next = I18n.current() === "vi" ? "en" : "vi";
        await I18n.setLang(next);
        refresh();
      });
      refresh();
    }
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;"
    }[c]));
  }
})();

/**
 * Cart store — localStorage backed, dùng chung cho shop.html, cart.html, dashboard.
 *
 * Giai đoạn 5: server sync khi user đã login.
 *   - Guest: localStorage thuần
 *   - Logged-in: dual-write (localStorage + POST /api/cart) — debounce 500ms
 *   - Login event → call /api/cart/sync (merge), replace localStorage với server result
 */
(function (global) {
  const KEY = "posefit_cart";
  let _syncTimer = null;
  const SYNC_DEBOUNCE = 500;

  function read() {
    try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch { return []; }
  }
  function write(items) {
    localStorage.setItem(KEY, JSON.stringify(items));
    syncBadges();
    if (global.Auth && global.Auth.isLoggedIn && global.Auth.isLoggedIn()) {
      _scheduleServerSync();
    }
  }

  // Debounced server sync — push localStorage state lên server
  function _scheduleServerSync() {
    if (_syncTimer) clearTimeout(_syncTimer);
    _syncTimer = setTimeout(_pushToServer, SYNC_DEBOUNCE);
  }

  async function _pushToServer() {
    if (!global.PoseFitAPI || !global.Auth || !global.Auth.isLoggedIn()) return;
    const items = read().map(i => ({
      product_id: i.product_id, quantity: i.quantity,
    }));
    try {
      const r = await PoseFitAPI.cartSync(items);
      // Server có thể có items mà local không có (cap stock, etc.) → replace local
      const serverItems = (r.data && r.data.items) || [];
      _replaceLocalWithServer(serverItems);
    } catch (e) {
      // Best-effort, không phá UX
      console.warn("[cart] server sync fail:", e.message);
    }
  }

  function _replaceLocalWithServer(serverItems) {
    const items = serverItems.map(it => ({
      product_id: it.ProductID,
      name: it.Name,
      price: it.Price,
      image: it.ImageURL,
      category: it.Category,
      stock: it.StockQty,
      quantity: it.Quantity,
    }));
    localStorage.setItem(KEY, JSON.stringify(items));
    syncBadges();
  }

  // Public sync — gọi khi vừa login (merge local + server)
  async function syncOnLogin() {
    if (!global.PoseFitAPI || !global.Auth || !global.Auth.isLoggedIn()) return;
    const local = read().map(i => ({ product_id: i.product_id, quantity: i.quantity }));
    try {
      const r = await PoseFitAPI.cartSync(local);
      _replaceLocalWithServer((r.data && r.data.items) || []);
      const merged = r.data && r.data.merged;
      if (merged) {
        global.Toast && Toast.success(`Đã đồng bộ giỏ hàng (${merged} thay đổi)`);
      }
    } catch (e) {
      console.warn("[cart] sync on login fail:", e.message);
    }
  }

  function add(product, qty = 1) {
    const items = read();
    const ex = items.find(i => i.product_id === product.ProductID);
    if (ex) ex.quantity += qty;
    else items.push({
      product_id: product.ProductID, name: product.Name,
      price: product.Price, image: product.ImageURL, category: product.Category,
      stock: product.StockQty, quantity: qty
    });
    write(items);
  }
  function setQty(pid, qty) {
    let items = read();
    const item = items.find(i => i.product_id === pid);
    if (!item) return;
    if (qty <= 0) items = items.filter(i => i.product_id !== pid);
    else item.quantity = Math.min(qty, item.stock || 999);
    write(items);
  }
  function remove(pid) { write(read().filter(i => i.product_id !== pid)); }
  function clear() {
    write([]);
    if (global.Auth && global.Auth.isLoggedIn() && global.PoseFitAPI) {
      PoseFitAPI.cartClear().catch(() => {});
    }
  }
  function count() { return read().reduce((s, i) => s + i.quantity, 0); }
  function total() { return read().reduce((s, i) => s + i.quantity * i.price, 0); }

  function syncBadges() {
    const c = count();
    document.querySelectorAll("#cart-badge,#cart-count").forEach(el => el.textContent = c);
  }

  document.addEventListener("DOMContentLoaded", syncBadges);

  // Cross-tab sync (storage event)
  window.addEventListener("storage", (e) => {
    if (e.key === KEY) syncBadges();
  });

  global.Cart = {
    read, add, setQty, remove, clear, count, total, syncBadges, syncOnLogin,
  };
})(window);

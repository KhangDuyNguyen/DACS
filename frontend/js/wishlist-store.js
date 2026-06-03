/**
 * Wishlist store — cache wishlist IDs để render heart icons nhanh không cần fetch mỗi card.
 *
 * Behavior:
 *   - Lazy load: lần đầu cần check → fetch /api/wishlist + cache localStorage
 *   - add/remove: optimistic update + API call
 *   - Guest (chưa login): chỉ trả false cho mọi has() — không cho thêm
 */
(function (global) {
  const KEY = "posefit_wishlist_ids";
  let _ids = null;
  let _loading = null;

  function _read() {
    try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch { return []; }
  }
  function _write(ids) {
    localStorage.setItem(KEY, JSON.stringify(ids));
  }

  async function ensureLoaded() {
    if (_ids !== null) return _ids;
    if (!global.Auth || !Auth.isLoggedIn() || !global.PoseFitAPI) {
      _ids = [];
      return _ids;
    }
    if (_loading) return _loading;
    _loading = (async () => {
      try {
        const r = await PoseFitAPI.wishlistList();
        const items = (r.data && r.data.items) || [];
        _ids = items.map(it => it.ProductID);
        _write(_ids);
      } catch (e) {
        // Fallback localStorage cache
        _ids = _read();
      } finally {
        _loading = null;
      }
      return _ids;
    })();
    return _loading;
  }

  async function has(productId) {
    if (!global.Auth || !Auth.isLoggedIn()) return false;
    const ids = await ensureLoaded();
    return ids.includes(productId);
  }

  async function add(productId) {
    if (!global.Auth || !Auth.isLoggedIn()) {
      global.Toast && Toast.warn("Đăng nhập để thêm vào yêu thích");
      return false;
    }
    try {
      await PoseFitAPI.wishlistAdd(productId);
      const ids = await ensureLoaded();
      if (!ids.includes(productId)) ids.push(productId);
      _write(ids);
      global.Toast && Toast.success("Đã thêm vào yêu thích");
      return true;
    } catch (e) {
      global.Toast && Toast.error(e.message);
      return false;
    }
  }

  async function remove(productId) {
    if (!global.Auth || !Auth.isLoggedIn()) return;
    try {
      await PoseFitAPI.wishlistRemove(productId);
      const ids = await ensureLoaded();
      const idx = ids.indexOf(productId);
      if (idx >= 0) ids.splice(idx, 1);
      _write(ids);
      global.Toast && Toast.info("Đã xoá khỏi yêu thích");
    } catch (e) {
      global.Toast && Toast.error(e.message);
    }
  }

  async function toggle(productId) {
    return (await has(productId)) ? (await remove(productId), false) : await add(productId);
  }

  function reset() {
    _ids = null;
    localStorage.removeItem(KEY);
  }

  global.Wishlist = { has, add, remove, toggle, ensureLoaded, reset };
})(window);

/**
 * Product detail modal — show full product + reviews list + write review form.
 *
 * Public:
 *   ProductDetail.open(productId)
 */
(function (global) {
  async function open(productId) {
    if (!productId) return;
    try {
      const r = await PoseFitAPI.product(productId);
      const product = r.data;
      const reviewsRes = await PoseFitAPI.reviewsForProduct(productId, 1).catch(() => null);
      const reviewsData = reviewsRes && reviewsRes.data || { items: [], avg_rating: 0, total: 0 };

      const html = renderModal(product, reviewsData);
      UI.openModal(html, {
        onMount(modal) { bind(modal, product, reviewsData); },
      });
    } catch (e) {
      Toast.error(e.message);
    }
  }

  function renderModal(p, reviews) {
    const stockOut = (p.StockQty || 0) <= 0;
    const sale = p.OriginalPrice && p.OriginalPrice > p.Price;
    const pct = sale ? Math.round((1 - p.Price / p.OriginalPrice) * 100) : 0;
    const thumb = window.Img ? Img.productImg(p.Category, p.Name) : "";
    const isLogged = Auth && Auth.isLoggedIn();

    return `
      <button class="modal-close" data-close>&times;</button>
      <div class="pd-thumb">${thumb}</div>
      <div class="pd-cat">${escape(p.Category)}</div>
      <h2 class="pd-name">${escape(p.Name)}</h2>
      <div class="pd-price-row">
        <span class="pd-price">${UI.money(p.Price)}</span>
        ${sale ? `<span class="pd-original">${UI.money(p.OriginalPrice)}</span>` : ""}
        ${sale ? `<span class="sale-tag" style="margin-left:auto">-${pct}%</span>` : ""}
      </div>
      <p>${escape(p.Description || "Sản phẩm chính hãng, ship trong 1-3 ngày toàn quốc.")}</p>

      <div class="flex gap-2 mt-2">
        <button class="btn btn-primary btn-block btn-lg" id="pd-add-cart" ${stockOut ? "disabled" : ""}>
          <i class="fas fa-cart-plus"></i> ${stockOut ? "Hết hàng" : "Thêm vào giỏ"}
        </button>
      </div>

      <!-- Reviews section -->
      <div class="pd-section">
        <div class="reviews-summary">
          <div class="reviews-summary-avg">${(reviews.avg_rating || 0).toFixed(1)}</div>
          <div>
            <div class="reviews-summary-stars">${stars(Math.round(reviews.avg_rating || 0))}</div>
            <div class="reviews-summary-count">${reviews.total || 0} đánh giá</div>
          </div>
        </div>

        ${(reviews.items || []).length === 0
          ? `<p class="text-muted text-center" style="padding:14px">Chưa có đánh giá nào — hãy là người đầu tiên!</p>`
          : reviews.items.map(r => renderReviewItem(r)).join("")
        }
      </div>

      ${isLogged ? `
        <div class="pd-section">
          <h3>Viết đánh giá</h3>
          <form id="pd-review-form" novalidate>
            <div class="form-group">
              <label class="label">Đánh giá của bạn</label>
              <div class="star-rating" id="pd-stars" aria-label="Chọn số sao">
                ${[1,2,3,4,5].map(n => `<i class="far fa-star star" data-n="${n}" tabindex="0" role="button" aria-label="${n} sao"></i>`).join("")}
              </div>
              <input type="hidden" name="rating" id="pd-rating-input" value="0" />
              <div class="form-error" data-err="rating"></div>
            </div>
            <div class="form-group">
              <label class="label">Bình luận (tuỳ chọn)</label>
              <textarea class="textarea" name="comment" maxlength="1000" rows="3"
                        placeholder="Chia sẻ trải nghiệm của bạn..."></textarea>
            </div>
            <button type="submit" class="btn btn-primary btn-block">
              <i class="fas fa-paper-plane"></i> Gửi đánh giá
            </button>
          </form>
        </div>
      ` : `
        <div class="pd-section text-center">
          <p class="text-muted">Đăng nhập để viết đánh giá.</p>
          <a href="index.html?action=login" class="btn btn-primary">
            <i class="fas fa-sign-in-alt"></i> Đăng nhập
          </a>
        </div>
      `}
    `;
  }

  function renderReviewItem(r) {
    const date = (r.CreatedAt || "").slice(0, 10);
    const initials = (r.FullName || r.Username || "?").trim().split(/\s+/)
      .slice(-2).map(x => x[0]).join("").toUpperCase();
    return `
      <article class="review-item">
        <div class="review-item-head">
          <div class="avatar" style="width:32px;height:32px;font-size:0.8rem;
                background:linear-gradient(135deg,#00D46A,#06A85B);">${escape(initials)}</div>
          <strong>${escape(r.FullName || r.Username || "Khách")}</strong>
          <span class="review-date">${escape(date)}</span>
        </div>
        <div class="review-stars">${stars(r.Rating)}</div>
        ${r.Comment ? `<p class="review-comment">${escape(r.Comment)}</p>` : ""}
      </article>
    `;
  }

  function stars(n) {
    let s = "";
    for (let i = 1; i <= 5; i++) {
      s += `<i class="fa${i <= n ? "s" : "r"} fa-star"></i> `;
    }
    return s;
  }

  function bind(modal, product, reviews) {
    // Add to cart
    const addBtn = modal.querySelector("#pd-add-cart");
    if (addBtn) {
      addBtn.addEventListener("click", () => {
        Cart.add(product, 1);
        Toast.success(`Đã thêm "${product.Name}" vào giỏ`);
      });
    }

    // Star rating selector
    const stars = modal.querySelectorAll("#pd-stars .star");
    const ratingInput = modal.querySelector("#pd-rating-input");
    let currentRating = 0;

    function paintStars(n) {
      stars.forEach((s, idx) => {
        const filled = (idx + 1) <= n;
        s.classList.toggle("active", filled);
        s.classList.toggle("fas", filled);
        s.classList.toggle("far", !filled);
      });
    }
    stars.forEach((s, idx) => {
      s.addEventListener("click", () => {
        currentRating = idx + 1;
        ratingInput.value = currentRating;
        paintStars(currentRating);
      });
      s.addEventListener("mouseenter", () => paintStars(idx + 1));
      s.addEventListener("mouseleave", () => paintStars(currentRating));
      s.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          currentRating = idx + 1;
          ratingInput.value = currentRating;
          paintStars(currentRating);
        }
      });
    });

    // Submit review
    const form = modal.querySelector("#pd-review-form");
    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        modal.querySelectorAll(".form-error").forEach(el => el.textContent = "");

        const rating = parseInt(ratingInput.value);
        if (!rating || rating < 1) {
          const errEl = modal.querySelector('[data-err="rating"]');
          if (errEl) errEl.textContent = "Hãy chọn số sao";
          return;
        }

        const fd = new FormData(form);
        try {
          await PoseFitAPI.reviewCreate(product.ProductID, {
            rating,
            comment: (fd.get("comment") || "").trim() || null,
          });
          Toast.success("Đã đăng đánh giá");
          // Đóng modal + mở lại để refresh
          const closeBtn = modal.querySelector("[data-close]");
          if (closeBtn) closeBtn.click();
          setTimeout(() => open(product.ProductID), 250);
        } catch (e2) {
          if (e2.message && e2.message.includes("đã đánh giá")) {
            Toast.warn("Bạn đã đánh giá sản phẩm này rồi");
          } else {
            Toast.error(e2.message);
          }
        }
      });
    }
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;"
    }[c]));
  }

  global.ProductDetail = { open };
})(window);

/**
 * Img — illustration library.
 * Public API: exerciseThumb, productImg, avatar, heroIllustration, emptyState.
 * Each function returns an HTML string. Real photos load first; SVG renders on error.
 */
(function (global) {

  // ---------------------------------------------------------------------------
  // Color palette by category (used by SVG fallbacks)
  // ---------------------------------------------------------------------------
  const EX_THEME = {
    Squat:    { from: "#FF6B6B", to: "#C92A2A", glyph: "🏋️" },
    "Push-up":{ from: "#4DABF7", to: "#1864AB", glyph: "💪" },
    Plank:    { from: "#9775FA", to: "#5F3DC4", glyph: "🧘" },
    Cardio:   { from: "#FFB347", to: "#E8590C", glyph: "❤️" },
    Core:     { from: "#FFD93D", to: "#F08C00", glyph: "🔥" },
    default:  { from: "#00D46A", to: "#06A85B", glyph: "🏃" },
  };

  const PR_THEME = {
    "Thực phẩm": { from: "#00D46A", to: "#06A85B", kind: "bottle" },
    "Thiết bị":  { from: "#1E90FF", to: "#0B5FBF", kind: "dumbbell" },
    default:     { from: "#9775FA", to: "#5F3DC4", kind: "box" },
  };

  const AVATAR_GRADIENTS = [
    ["#00D46A", "#06A85B"], ["#1E90FF", "#0B5FBF"], ["#FF6B6B", "#C92A2A"],
    ["#9775FA", "#5F3DC4"], ["#FFB347", "#E8590C"], ["#4DABF7", "#1864AB"],
    ["#FFD93D", "#F08C00"], ["#20C997", "#0CA678"],
  ];

  // ---------------------------------------------------------------------------
  // Real image URLs — loaded first; SVG renders on onerror
  // All photo IDs verified 200 OK on Unsplash CDN.
  // ---------------------------------------------------------------------------
  const _ex = (id) => `https://images.unsplash.com/photo-${id}?w=800&h=450&fit=crop&auto=format`;
  const _pr = (id) => `https://images.unsplash.com/photo-${id}?w=800&h=560&fit=crop&auto=format`;

  // Per-category fallback (when name keyword doesn't match)
  const EXERCISE_PHOTO = {
    "Squat":    _ex("1534438327276-14e5300c3a48"),
    "Push-up":  _ex("1571019614242-c5c5dee9f50b"),
    "Plank":    _ex("1544367567-0f2fcb009e0b"),
    "Cardio":   _ex("1571019613454-1cb2f99b2d8b"),
    "Core":     _ex("1607962837359-5e7e89f86776"),
    "Lunge":    _ex("1434596922112-19c563067271"),
    "default":  _ex("1517836357463-d25dfeac3438"),
  };

  // Keyword → photo URL, checked in order (first match wins).
  // Lets specific exercises like "Bicep curl" get a bicep photo instead of generic Cardio.
  const EXERCISE_NAME_PHOTOS = [
    [/squat/i,                          _ex("1534438327276-14e5300c3a48")],
    [/push.?up|chống.?đẩy/i,            _ex("1571019614242-c5c5dee9f50b")],
    [/plank/i,                          _ex("1544367567-0f2fcb009e0b")],
    [/burpee/i,                         _ex("1601422407692-ec4eeec1d9b3")],
    [/crunch|gập.?bụng/i,               _ex("1607962837359-5e7e89f86776")],
    [/lunge/i,                          _ex("1434596922112-19c563067271")],
    [/bicep|curl/i,                     _ex("1581009146145-b5ef050c2e1e")],
    [/jumping.?jack/i,                  _ex("1611672585731-fa10603fb9e0")],
    [/mountain.?climber|leo.?núi/i,     _ex("1601422407692-ec4eeec1d9b3")],
    [/leg.?raise|nâng.?chân/i,          _ex("1607962837359-5e7e89f86776")],
  ];

  const PRODUCT_PHOTO = {
    "Thực phẩm": _pr("1532550907401-a500c9a57435"),
    "Thiết bị":  _pr("1583454110551-21f2fa2afe61"),
    "default":   _pr("1583454110551-21f2fa2afe61"),
  };

  // Keyword → photo URL, first match wins. Vietnamese + English aliases.
  const PRODUCT_NAME_PHOTOS = [
    // Thực phẩm (supplements / food)
    [/whey/i,                                _pr("1593095948071-474c5cc2989d")],
    [/bcaa/i,                                _pr("1532550907401-a500c9a57435")],
    [/pre.?workout|\bc4\b/i,                 _pr("1505751172876-fa1923c5c528")],
    [/creatine/i,                            _pr("1612531385446-f7e6d131e1d0")],
    [/mass.?gainer|tăng cân/i,               _pr("1593079831268-3381b0db4a77")],
    [/glutamine/i,                           _pr("1612531385446-f7e6d131e1d0")],
    [/omega|fish.?oil|dầu.?cá/i,             _pr("1505751172876-fa1923c5c528")],
    [/vitamin|multi/i,                       _pr("1505751172876-fa1923c5c528")],
    [/protein.?bar|thanh.*protein/i,         _pr("1614583224978-f05ce51ef5fa")],
    [/l.?carnitine/i,                        _pr("1612531385446-f7e6d131e1d0")],
    // Thiết bị (equipment / apparel)
    [/dây nhảy|jump.?rope/i,                 _pr("1518310383802-640c2de311b2")],
    [/push.?up.?bar/i,                       _pr("1571019614242-c5c5dee9f50b")],
    [/tạ tay|tạ điều chỉnh|dumbbell/i,       _pr("1517836357463-d25dfeac3438")],
    [/thảm.*yoga|yoga.?mat/i,                _pr("1574680096145-d05b474e2155")],
    [/bóng.*yoga|yoga.?ball|pilates/i,       _pr("1574680096145-d05b474e2155")],
    [/dây.*kháng|resistance/i,               _pr("1607962837359-5e7e89f86776")],
    [/xà đơn|pull.?up.?bar/i,                _pr("1611672585731-fa10603fb9e0")],
    [/con lăn|foam.?roller/i,                _pr("1571019613454-1cb2f99b2d8b")],
    [/áo.*gym|gym.*shirt|áo tập/i,           _pr("1581009146145-b5ef050c2e1e")],
    [/quần|legging/i,                        _pr("1571902943202-507ec2618e8f")],
    [/găng tay|glove/i,                      _pr("1581009146145-b5ef050c2e1e")],
    [/shaker|bình lắc/i,                     _pr("1626197031507-c17099753214")],
    [/đai.*lưng|đai.*tạ|weight.?belt/i,      _pr("1611672585731-fa10603fb9e0")],
    [/máy chạy bộ|treadmill/i,               _pr("1571019613454-1cb2f99b2d8b")],
    [/đồng hồ|smartwatch|fitness.?watch/i,   _pr("1551816230-ef5deaed4a26")],
  ];

  function _pickExercisePhoto(category, name) {
    const n = String(name || "");
    for (const [re, url] of EXERCISE_NAME_PHOTOS) {
      if (re.test(n)) return url;
    }
    return EXERCISE_PHOTO[category] || EXERCISE_PHOTO.default;
  }

  function _pickProductPhoto(category, name) {
    const n = String(name || "");
    for (const [re, url] of PRODUCT_NAME_PHOTOS) {
      if (re.test(n)) return url;
    }
    return PRODUCT_PHOTO[category] || PRODUCT_PHOTO.default;
  }

  // ---------------------------------------------------------------------------
  // Helpers
  // ---------------------------------------------------------------------------
  function hashStr(s) {
    s = String(s || "");
    let h = 0;
    for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0;
    return Math.abs(h);
  }

  function safe(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g,
      c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));
  }

  // ---------------------------------------------------------------------------
  // SVG FALLBACKS (private — called via Img.__exSvg / __prSvg on onerror)
  // ---------------------------------------------------------------------------
  function _exerciseThumbSvg(category, name) {
    const t = EX_THEME[category] || EX_THEME.default;
    const id = "exg_" + hashStr(name + category);
    return `
      <svg viewBox="0 0 400 220" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid slice" class="img-svg">
        <defs>
          <linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%"   stop-color="${t.from}" />
            <stop offset="100%" stop-color="${t.to}" />
          </linearGradient>
          <radialGradient id="${id}_glow" cx="0.7" cy="0.3" r="0.7">
            <stop offset="0%"   stop-color="rgba(255,255,255,0.35)" />
            <stop offset="100%" stop-color="rgba(255,255,255,0)" />
          </radialGradient>
        </defs>
        <rect width="400" height="220" fill="url(#${id})" />
        <rect width="400" height="220" fill="url(#${id}_glow)" />
        <circle cx="60"  cy="50"  r="40" fill="rgba(255,255,255,0.1)" />
        <circle cx="350" cy="190" r="60" fill="rgba(0,0,0,0.15)" />
        <circle cx="320" cy="40"  r="18" fill="rgba(255,255,255,0.18)" />
        <text x="200" y="135" text-anchor="middle" font-size="80" font-family="Apple Color Emoji,Segoe UI Emoji">
          ${t.glyph}
        </text>
        <text x="200" y="195" text-anchor="middle" font-size="14" font-weight="700" fill="rgba(255,255,255,0.92)"
              font-family="Inter,-apple-system,system-ui,sans-serif" letter-spacing="2">
          ${safe(category.toUpperCase())}
        </text>
      </svg>
    `;
  }

  function _productImgSvg(category, name) {
    const t = PR_THEME[category] || PR_THEME.default;
    const id = "prg_" + hashStr(name + category);
    let silhouette = "";
    if (t.kind === "bottle") {
      silhouette = `
        <rect x="160" y="60"  width="80" height="20" rx="4" fill="rgba(255,255,255,0.95)" />
        <rect x="155" y="80"  width="90" height="160" rx="8" fill="rgba(255,255,255,0.95)" />
        <rect x="170" y="120" width="60" height="50" rx="2" fill="rgba(0,0,0,0.18)" />
        <text x="200" y="153" text-anchor="middle" font-size="16" font-weight="800" fill="${t.to}"
              font-family="Inter,sans-serif">PROTEIN</text>
      `;
    } else if (t.kind === "dumbbell") {
      silhouette = `
        <rect x="150" y="135" width="100" height="20" rx="4" fill="rgba(255,255,255,0.95)" />
        <rect x="120" y="115" width="40"  height="60" rx="6" fill="rgba(255,255,255,0.95)" />
        <rect x="240" y="115" width="40"  height="60" rx="6" fill="rgba(255,255,255,0.95)" />
        <rect x="105" y="125" width="20"  height="40" rx="4" fill="rgba(255,255,255,0.95)" />
        <rect x="275" y="125" width="20"  height="40" rx="4" fill="rgba(255,255,255,0.95)" />
      `;
    } else {
      silhouette = `
        <rect x="140" y="100" width="120" height="100" rx="6" fill="rgba(255,255,255,0.95)" />
        <path d="M140,140 L260,140" stroke="${t.to}" stroke-width="3" />
      `;
    }
    return `
      <svg viewBox="0 0 400 280" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid slice" class="img-svg">
        <defs>
          <linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%"   stop-color="${t.from}" />
            <stop offset="100%" stop-color="${t.to}" />
          </linearGradient>
        </defs>
        <rect width="400" height="280" fill="url(#${id})" />
        <circle cx="80"  cy="60"  r="50" fill="rgba(255,255,255,0.12)" />
        <circle cx="360" cy="240" r="80" fill="rgba(0,0,0,0.15)" />
        ${silhouette}
      </svg>
    `;
  }

  // ---------------------------------------------------------------------------
  // PUBLIC: exercise thumbnail — real photo + SVG fallback
  // ---------------------------------------------------------------------------
  function exerciseThumb(category, name) {
    const url = _pickExercisePhoto(category, name);
    return `
      <div class="real-img-wrap" data-c="${safe(category)}" data-n="${safe(name)}"
           style="position:relative;width:100%;height:100%;overflow:hidden">
        <img src="${url}" alt="${safe(name)}"
             style="width:100%;height:100%;object-fit:cover;display:block"
             onerror="var p=this.parentElement;p.innerHTML=Img.__exSvg(p.dataset.c,p.dataset.n)" />
        <div style="position:absolute;inset:0;background:linear-gradient(to top,rgba(0,0,0,.55) 0%,transparent 55%)"></div>
        <span style="position:absolute;bottom:8px;left:12px;font-size:11px;font-weight:800;
                     letter-spacing:1.5px;color:rgba(255,255,255,.9);text-shadow:0 1px 4px rgba(0,0,0,.6)">
          ${safe(category.toUpperCase())}
        </span>
      </div>`;
  }

  // ---------------------------------------------------------------------------
  // PUBLIC: product image — real photo + SVG fallback
  // ---------------------------------------------------------------------------
  function productImg(category, name) {
    const url = _pickProductPhoto(category, name);
    return `
      <div class="real-img-wrap" data-c="${safe(category)}" data-n="${safe(name)}"
           style="position:relative;width:100%;height:100%;overflow:hidden">
        <img src="${url}" alt="${safe(name)}"
             style="width:100%;height:100%;object-fit:cover;display:block"
             onerror="var p=this.parentElement;p.innerHTML=Img.__prSvg(p.dataset.c,p.dataset.n)" />
      </div>`;
  }

  // ---------------------------------------------------------------------------
  // Avatar — gradient circle with initials
  // ---------------------------------------------------------------------------
  function getInitials(fullName) {
    const s = String(fullName || "").trim();
    if (!s) return "U";
    const parts = s.split(/\s+/);
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }

  function avatarColors(seed) {
    const idx = hashStr(seed) % AVATAR_GRADIENTS.length;
    return AVATAR_GRADIENTS[idx];
  }

  function avatar(fullName, size = 40, opts = {}) {
    const initials = getInitials(fullName);
    const [from, to] = avatarColors(opts.seed || fullName || initials);
    const fontSize = Math.round(size * 0.42);
    const url = opts.avatarUrl;
    if (url) {
      return `<span class="avatar avatar-img" style="width:${size}px;height:${size}px">
        <img src="${safe(url)}" alt="${safe(initials)}" onerror="this.parentElement.outerHTML=Img.avatar(${JSON.stringify(fullName)},${size})" />
      </span>`;
    }
    return `<span class="avatar" style="width:${size}px;height:${size}px;
      background:linear-gradient(135deg,${from},${to});
      font-size:${fontSize}px">${safe(initials)}</span>`;
  }

  // ---------------------------------------------------------------------------
  // Hero illustration — athlete + floating stat cards
  // ---------------------------------------------------------------------------
  function heroIllustration() {
    return `
      <svg viewBox="0 0 480 480" xmlns="http://www.w3.org/2000/svg" class="hero-illu">
        <defs>
          <linearGradient id="hi-bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%"   stop-color="rgba(0,212,106,0.15)" />
            <stop offset="100%" stop-color="rgba(30,144,255,0.1)" />
          </linearGradient>
          <linearGradient id="hi-ring" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#00D46A" />
            <stop offset="100%" stop-color="#1E90FF" />
          </linearGradient>
          <linearGradient id="hi-body" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#1A3050" />
            <stop offset="100%" stop-color="#0E1E36" />
          </linearGradient>
        </defs>
        <circle cx="240" cy="240" r="200" fill="url(#hi-bg)" />
        <g transform="translate(240,240)">
          <circle r="170" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="14" />
          <circle r="170" fill="none" stroke="url(#hi-ring)" stroke-width="14" stroke-linecap="round"
                  stroke-dasharray="900 1068" transform="rotate(-90)">
            <animate attributeName="stroke-dasharray" from="0 1068" to="900 1068" dur="1.6s" fill="freeze" />
          </circle>
          <circle r="140" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="12" />
          <circle r="140" fill="none" stroke="#FFB347" stroke-width="12" stroke-linecap="round"
                  stroke-dasharray="640 880" transform="rotate(-90)">
            <animate attributeName="stroke-dasharray" from="0 880" to="640 880" dur="1.8s" fill="freeze" />
          </circle>
          <circle r="112" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="10" />
          <circle r="112" fill="none" stroke="#FF6B6B" stroke-width="10" stroke-linecap="round"
                  stroke-dasharray="500 704" transform="rotate(-90)">
            <animate attributeName="stroke-dasharray" from="0 704" to="500 704" dur="2s" fill="freeze" />
          </circle>
        </g>
        <g transform="translate(240,240)" stroke="#00D46A" stroke-width="6" stroke-linecap="round" fill="none">
          <circle cx="0" cy="-70" r="18" fill="url(#hi-body)" stroke="#00D46A" />
          <line x1="0" y1="-52" x2="0" y2="0" />
          <line x1="0" y1="-30" x2="-40" y2="-10" />
          <line x1="0" y1="-30" x2="40" y2="-10" />
          <line x1="0" y1="0" x2="-30" y2="40" />
          <line x1="-30" y1="40" x2="-25" y2="80" />
          <line x1="0" y1="0" x2="30" y2="40" />
          <line x1="30" y1="40" x2="25" y2="80" />
          <circle cx="0" cy="-30" r="4" fill="#00D46A" />
          <circle cx="0" cy="0" r="4" fill="#00D46A" />
          <circle cx="-30" cy="40" r="4" fill="#FFB347" />
          <circle cx="30" cy="40" r="4" fill="#FFB347" />
        </g>
        <g class="hi-card" transform="translate(28,72)">
          <rect width="130" height="58" rx="12" fill="#0E1E36" stroke="rgba(255,255,255,0.1)" />
          <text x="14" y="24" font-size="10" fill="#5A7A9A" font-family="Inter,sans-serif">REPS</text>
          <text x="14" y="46" font-size="20" font-weight="800" fill="#fff" font-family="Inter,sans-serif">23</text>
          <circle cx="105" cy="29" r="14" fill="rgba(0,212,106,0.18)" />
          <text x="105" y="34" text-anchor="middle" font-size="14" fill="#00D46A">↑</text>
        </g>
        <g class="hi-card" transform="translate(322,90)">
          <rect width="130" height="58" rx="12" fill="#0E1E36" stroke="rgba(255,255,255,0.1)" />
          <text x="14" y="24" font-size="10" fill="#5A7A9A" font-family="Inter,sans-serif">FORM</text>
          <text x="14" y="46" font-size="20" font-weight="800" fill="#00D46A" font-family="Inter,sans-serif">92%</text>
          <text x="100" y="40" font-size="20">⭐</text>
        </g>
        <g class="hi-card" transform="translate(40,360)">
          <rect width="160" height="64" rx="12" fill="#0E1E36" stroke="rgba(255,255,255,0.1)" />
          <text x="14" y="24" font-size="10" fill="#5A7A9A" font-family="Inter,sans-serif">CALORIES</text>
          <text x="14" y="48" font-size="22" font-weight="800" fill="#FFB347" font-family="Inter,sans-serif">74 cal</text>
          <text x="125" y="42" font-size="22">🔥</text>
        </g>
        <g class="hi-card" transform="translate(316,358)">
          <rect width="140" height="64" rx="12" fill="#0E1E36" stroke="rgba(255,255,255,0.1)" />
          <text x="14" y="24" font-size="10" fill="#5A7A9A" font-family="Inter,sans-serif">STREAK</text>
          <text x="14" y="48" font-size="22" font-weight="800" fill="#fff" font-family="Inter,sans-serif">12 ngày</text>
          <text x="105" y="42" font-size="22">⚡</text>
        </g>
      </svg>
    `;
  }

  // ---------------------------------------------------------------------------
  // Empty states
  // ---------------------------------------------------------------------------
  const EMPTY_DEFS = {
    workout: {
      title: "Chưa có buổi tập nào",
      sub:   "Bắt đầu buổi đầu tiên — AI Coach đang chờ bạn",
      cta:   { label: "Tập ngay", href: "workout.html", icon: "fa-play" },
      svg: `<svg viewBox="0 0 240 160" xmlns="http://www.w3.org/2000/svg">
          <circle cx="120" cy="80" r="60" fill="rgba(0,212,106,0.08)"/>
          <g transform="translate(120,80)" stroke="#00D46A" stroke-width="4" fill="none" stroke-linecap="round">
            <line x1="-30" y1="0" x2="30" y2="0" />
            <rect x="-44" y="-12" width="14" height="24" rx="3" fill="rgba(0,212,106,0.2)" />
            <rect x="30"  y="-12" width="14" height="24" rx="3" fill="rgba(0,212,106,0.2)" />
            <rect x="-50" y="-7" width="6" height="14" rx="2" fill="#00D46A" />
            <rect x="44"  y="-7" width="6" height="14" rx="2" fill="#00D46A" />
          </g></svg>`,
    },
    cart: {
      title: "Giỏ hàng đang trống",
      sub:   "Khám phá Shop để tìm whey, BCAA, thiết bị tập",
      cta:   { label: "Đến Shop", href: "shop.html", icon: "fa-store" },
      svg: `<svg viewBox="0 0 240 160" xmlns="http://www.w3.org/2000/svg">
          <circle cx="120" cy="80" r="60" fill="rgba(30,144,255,0.08)"/>
          <g transform="translate(120,80)" stroke="#1E90FF" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round">
            <path d="M-40,-20 L-30,-20 L-22,30 L28,30 L34,-5 L-26,-5" />
            <circle cx="-15" cy="44" r="6" fill="#1E90FF" />
            <circle cx="22"  cy="44" r="6" fill="#1E90FF" />
          </g></svg>`,
    },
    orders: {
      title: "Chưa có đơn hàng",
      sub:   "Đơn hàng của bạn sẽ hiển thị tại đây sau khi đặt",
      cta:   { label: "Mua sắm", href: "shop.html", icon: "fa-shopping-bag" },
      svg: `<svg viewBox="0 0 240 160" xmlns="http://www.w3.org/2000/svg">
          <circle cx="120" cy="80" r="60" fill="rgba(151,117,250,0.08)"/>
          <g transform="translate(120,80)">
            <rect x="-32" y="-25" width="64" height="50" rx="6" fill="none" stroke="#9775FA" stroke-width="3" />
            <path d="M-32,-10 L32,-10" stroke="#9775FA" stroke-width="3" />
            <circle cx="-16" cy="8" r="3" fill="#9775FA" />
            <circle cx="0"  cy="8" r="3" fill="#9775FA" />
            <circle cx="16" cy="8" r="3" fill="#9775FA" />
          </g></svg>`,
    },
    search: {
      title: "Không tìm thấy kết quả",
      sub:   "Thử từ khoá khác hoặc xoá bộ lọc",
      cta:   null,
      svg: `<svg viewBox="0 0 240 160" xmlns="http://www.w3.org/2000/svg">
          <circle cx="120" cy="80" r="60" fill="rgba(255,179,71,0.08)"/>
          <g transform="translate(120,80)" fill="none" stroke="#FFB347" stroke-width="4" stroke-linecap="round">
            <circle cx="-8" cy="-8" r="22" />
            <line x1="10" y1="10" x2="30" y2="30" />
          </g></svg>`,
    },
    error: {
      title: "Đã có lỗi xảy ra",
      sub:   "Vui lòng thử lại hoặc liên hệ hỗ trợ",
      cta:   null,
      svg: `<svg viewBox="0 0 240 160" xmlns="http://www.w3.org/2000/svg">
          <circle cx="120" cy="80" r="60" fill="rgba(255,107,107,0.08)"/>
          <g transform="translate(120,80)">
            <circle cx="0" cy="0" r="32" fill="none" stroke="#FF6B6B" stroke-width="4" />
            <line x1="0" y1="-14" x2="0" y2="6" stroke="#FF6B6B" stroke-width="5" stroke-linecap="round" />
            <circle cx="0" cy="16" r="3" fill="#FF6B6B" />
          </g></svg>`,
    },
  };

  function emptyState(kind, opts = {}) {
    const def = EMPTY_DEFS[kind] || EMPTY_DEFS.search;
    const title = opts.title || def.title;
    const sub   = opts.sub   || def.sub;
    const cta   = opts.cta === undefined ? def.cta : opts.cta;
    const ctaHtml = cta ? `<a href="${safe(cta.href)}" class="btn btn-primary mt-2">
        <i class="fas ${safe(cta.icon || "fa-arrow-right")}"></i> ${safe(cta.label)}
      </a>` : "";
    return `<div class="empty-state-rich">
      ${def.svg}
      <h3>${safe(title)}</h3>
      <p class="text-muted">${safe(sub)}</p>
      ${ctaHtml}
    </div>`;
  }

  // ---------------------------------------------------------------------------
  // Public API
  // ---------------------------------------------------------------------------
  global.Img = {
    exerciseThumb,
    productImg,
    avatar,
    getInitials,
    avatarColors,
    heroIllustration,
    emptyState,
    // Private fallbacks exposed for onerror inline handlers:
    __exSvg: _exerciseThumbSvg,
    __prSvg: _productImgSvg,
  };
})(window);

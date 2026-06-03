/**
 * Plans page — list workout plans + enroll + show current plan progress.
 */
(function () {
  // Plans page là public list. Enroll yêu cầu login.
  const isLogged = Auth.isLoggedIn();

  document.addEventListener("DOMContentLoaded", async () => {
    UI.bindMobileSidebar();
    adaptSidebarForGuest();

    const nav = document.getElementById("nav-logout");
    if (nav) nav.addEventListener("click", (e) => {
      e.preventDefault();
      if (isLogged) Auth.logout();
      else location.href = "index.html";
    });

    if (isLogged) await loadCurrentPlan();
    await loadAllPlans();
  });

  function adaptSidebarForGuest() {
    if (Auth.isLoggedIn()) return;
    document.querySelectorAll('.sidebar-link[href="dashboard.html"], .sidebar-link[href="profile.html"]')
      .forEach(a => a.style.display = "none");
    const lo = document.getElementById("nav-logout");
    if (lo) {
      lo.innerHTML = '<i class="fas fa-sign-in-alt"></i> Đăng nhập';
      lo.href = "index.html";
    }
  }

  // ---------------------------------------------------------------------------
  // Current plan widget
  // ---------------------------------------------------------------------------
  async function loadCurrentPlan() {
    try {
      const r = await PoseFitAPI.myPlan();
      const plan = r.data;
      const wrap = document.getElementById("current-plan-card");
      if (!plan) {
        wrap.style.display = "none";
        return;
      }

      const totalDays = (plan.DurationWeeks || 4) * 7;
      const currentDay = plan.CurrentDay || 1;
      const pct = Math.min(100, Math.round((currentDay / totalDays) * 100));

      wrap.innerHTML = `
        <div class="cp-badge">🎯 Plan đang theo</div>
        <div class="cp-row">
          <div class="cp-info">
            <h3>${escape(plan.Name)}</h3>
            <p class="text-muted">${escape(plan.Description || "")}</p>
            <div class="cp-meta">
              <span><i class="fas fa-fire text-accent"></i> Difficulty ${plan.Difficulty}/5</span>
              <span><i class="fas fa-calendar text-blue"></i> ${plan.DurationWeeks} tuần</span>
              <span><i class="fas fa-flag" style="color:#FFB347"></i> Ngày ${currentDay}/${totalDays}</span>
            </div>
          </div>
          <div class="cp-actions">
            <button class="btn btn-primary btn-lg" id="btn-advance">
              <i class="fas fa-check"></i> Đánh dấu hôm nay xong
            </button>
            <a href="plans.html#detail-${plan.PlanID}" class="btn btn-secondary"
               onclick="event.preventDefault(); openPlanDetail(${plan.PlanID})">
              <i class="fas fa-list"></i> Xem chi tiết
            </a>
          </div>
        </div>
        <div class="cp-progress">
          <div class="cp-progress-fill" style="width:${pct}%"></div>
        </div>
        <div class="cp-progress-label">${pct}% hoàn thành</div>
      `;
      wrap.style.display = "block";
      document.getElementById("btn-advance").addEventListener("click", advanceDay);
    } catch (e) {
      console.warn("loadCurrentPlan err:", e.message);
    }
  }

  async function advanceDay() {
    try {
      const r = await PoseFitAPI.advancePlanDay();
      const data = r.data;
      if (data.completed) {
        UI.openModal(`
          <div style="text-align:center;padding:8px">
            <div style="font-size:5rem">🏆</div>
            <h2 style="color:var(--color-accent)">Chúc mừng!</h2>
            <p>Bạn đã hoàn thành plan này. Đã sẵn sàng cho thử thách mới?</p>
            <a href="plans.html" class="btn btn-primary btn-block mt-2"
               onclick="setTimeout(()=>location.reload(),200)">
              <i class="fas fa-rotate-right"></i> Chọn plan mới
            </a>
          </div>
        `);
      } else {
        UI.toast(`Đã ghi nhận ngày ${data.current_day}/${data.total_days}`, "success");
        setTimeout(() => location.reload(), 800);
      }
    } catch (e) {
      UI.toast(e.message, "error");
    }
  }

  // ---------------------------------------------------------------------------
  // All plans grid
  // ---------------------------------------------------------------------------
  async function loadAllPlans() {
    const grid = document.getElementById("plans-grid");
    try {
      const r = await PoseFitAPI.listPlans();
      const plans = r.data || [];
      if (!plans.length) {
        grid.innerHTML = `<p class="text-muted text-center" style="grid-column:1/-1;padding:40px">Chưa có plan nào.</p>`;
        return;
      }
      grid.innerHTML = plans.map(p => `
        <article class="plan-card" data-id="${p.PlanID}">
          <div class="plan-thumb plan-difficulty-${p.Difficulty}">
            <span class="plan-emoji">${diffIcon(p.Difficulty)}</span>
            <span class="plan-weeks">${p.DurationWeeks} tuần</span>
          </div>
          <div class="plan-body">
            <h3>${escape(p.Name)}</h3>
            <p class="text-muted">${escape(p.Description || "")}</p>
            <div class="plan-meta">
              ${stars(p.Difficulty)}
              <span class="text-muted">${p.DurationWeeks * 7} ngày</span>
            </div>
            <div class="plan-actions">
              <button class="btn btn-secondary" data-action="detail" data-id="${p.PlanID}">
                <i class="fas fa-info-circle"></i> Chi tiết
              </button>
              <button class="btn btn-primary" data-action="enroll" data-id="${p.PlanID}">
                <i class="fas fa-plus"></i> Tham gia
              </button>
            </div>
          </div>
        </article>
      `).join("");

      grid.querySelectorAll("[data-action=detail]").forEach(b => {
        b.addEventListener("click", () => openPlanDetail(parseInt(b.dataset.id)));
      });
      grid.querySelectorAll("[data-action=enroll]").forEach(b => {
        b.addEventListener("click", () => enrollPlan(parseInt(b.dataset.id)));
      });
    } catch (e) {
      grid.innerHTML = `<p class="text-muted text-center" style="grid-column:1/-1;padding:40px">${escape(e.message)}</p>`;
    }
  }

  async function openPlanDetail(planId) {
    try {
      const r = await PoseFitAPI.planDetail(planId);
      const plan = r.data;
      const exercisesByDay = {};
      (plan.exercises || []).forEach(ex => {
        const d = ex.DayOfWeek;
        if (!exercisesByDay[d]) exercisesByDay[d] = [];
        exercisesByDay[d].push(ex);
      });

      const dayNames = ["", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"];
      const days = Object.keys(exercisesByDay).sort((a, b) => +a - +b);

      const daysHtml = days.length === 0 ?
        `<p class="text-muted text-center">Plan chưa có bài tập nào</p>` :
        days.map(d => `
          <div class="plan-day">
            <h4>📅 ${dayNames[+d] || `Ngày ${d}`}</h4>
            <ul>
              ${exercisesByDay[d].map(ex => `
                <li>
                  <strong>${escape(ex.ExerciseName)}</strong>
                  <span class="text-muted">${ex.Sets} sets × ${ex.Reps} reps</span>
                </li>
              `).join("")}
            </ul>
          </div>
        `).join("");

      const modalHtml = `
        <button class="modal-close" data-close>&times;</button>
        <h2>${escape(plan.Name)}</h2>
        <p class="text-muted">${escape(plan.Description || "")}</p>
        <div class="plan-detail-meta mt-2">
          ${stars(plan.Difficulty)}
          <span><i class="fas fa-calendar text-blue"></i> ${plan.DurationWeeks} tuần · ${plan.DurationWeeks * 7} ngày</span>
        </div>
        <div class="plan-days mt-3">
          ${daysHtml}
        </div>
        <button class="btn btn-primary btn-block btn-lg mt-3" id="modal-enroll-${plan.PlanID}">
          <i class="fas fa-plus"></i> Tham gia plan này
        </button>
      `;
      UI.openModal(modalHtml);
      const btn = document.getElementById(`modal-enroll-${plan.PlanID}`);
      if (btn) btn.addEventListener("click", () => enrollPlan(plan.PlanID));
    } catch (e) {
      UI.toast(e.message, "error");
    }
  }

  // Expose openPlanDetail (current-plan-card calls inline)
  window.openPlanDetail = openPlanDetail;

  async function enrollPlan(planId) {
    if (!Auth.isLoggedIn()) {
      UI.toast("Cần đăng nhập để tham gia plan", "warn");
      setTimeout(() => location.href = "index.html?action=login", 1000);
      return;
    }
    try {
      await PoseFitAPI.enrollPlan(planId);
      UI.toast("Đã tham gia plan thành công!", "success");
      setTimeout(() => location.reload(), 800);
    } catch (e) {
      UI.toast(e.message, "error");
    }
  }

  function stars(n) {
    let s = "";
    for (let i = 1; i <= 5; i++) s += `<i class="fa${i <= n ? "s" : "r"} fa-star" style="color:#FFB347"></i>`;
    return `<span class="plan-stars">${s}</span>`;
  }

  function diffIcon(n) {
    if (n <= 1) return "🌱";
    if (n <= 2) return "💪";
    if (n <= 3) return "🔥";
    if (n <= 4) return "⚡";
    return "🚀";
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;"
    }[c]));
  }
})();

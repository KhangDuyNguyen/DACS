/**
 * Dashboard page — load user info, stats, charts, history, achievements.
 */
(function () {
  if (!Auth.requireLogin()) return;
  const u = Auth.getUser();

  document.addEventListener("DOMContentLoaded", async () => {
    UI.bindMobileSidebar();
    document.getElementById("nav-logout").addEventListener("click", (e) => { e.preventDefault(); Auth.logout(); });
    document.getElementById("user-name").textContent = u.full_name || u.username;
    document.getElementById("user-role").textContent = u.role || "User";
    document.getElementById("user-avatar").outerHTML =
      `<span id="user-avatar">${Img.avatar(u.full_name || u.username, 44, { avatarUrl: u.avatar_url })}</span>`;

    // Load progress + recent sessions in parallel (history lấy 50 để tính achievements chính xác hơn)
    const [progress, history] = await Promise.allSettled([
      PoseFitAPI.progress(u.user_id, 7),
      PoseFitAPI.sessionHistory(u.user_id, { page: 1, size: 50 }),
    ]);

    if (progress.status === "fulfilled") {
      renderStats(progress.value.data.summary);
      renderCharts(progress.value.data.daily);
    } else {
      UI.toast("Lỗi tải thống kê: " + progress.reason.message, "error");
      renderStats({});
    }

    if (history.status === "fulfilled") {
      const items = history.value.data.items || [];
      const summary = progress.status === "fulfilled" ? progress.value.data.summary : {};
      renderHistory(items.slice(0, 5));
      renderAchievements(items, summary);
    } else {
      document.getElementById("history-wrap").outerHTML =
        `<div id="history-wrap">${Img.emptyState("workout")}</div>`;
      renderAchievements([], {});
    }
  });

  // ---------------------------------------------------------------------------
  // Stats
  // ---------------------------------------------------------------------------
  function renderStats(s) {
    const total = s.total_sessions || 0;
    const cal   = Math.round(s.total_calories || 0);
    const streak= s.current_streak || 0;
    const score = Math.round(s.avg_form_score || 0);
    document.getElementById("stats-grid").innerHTML = `
      <div class="stat-card">
        <div class="stat-icon"><i class="fas fa-dumbbell"></i></div>
        <span class="stat-label">Tổng buổi tập (7 ngày)</span>
        <div class="stat-value">${total}</div>
        <div class="stat-trend"><i class="fas fa-arrow-up"></i> Hãy tập đều mỗi ngày</div>
      </div>
      <div class="stat-card blue">
        <div class="stat-icon"><i class="fas fa-fire"></i></div>
        <span class="stat-label">Calo đốt cháy</span>
        <div class="stat-value">${cal}</div>
        <div class="stat-trend">${cal > 0 ? "Bùng cháy nào!" : "Bắt đầu tập đi nào"}</div>
      </div>
      <div class="stat-card warn">
        <div class="stat-icon"><i class="fas fa-bolt"></i></div>
        <span class="stat-label">Streak hiện tại</span>
        <div class="stat-value">${streak} ngày</div>
        <div class="stat-trend">Liên tục là chìa khoá!</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-icon"><i class="fas fa-bullseye"></i></div>
        <span class="stat-label">Form score TB</span>
        <div class="stat-value">${score}%</div>
        <div class="stat-trend">${score >= 80 ? "Xuất sắc!" : score >= 60 ? "Khá" : "Cần cải thiện"}</div>
      </div>
    `;
  }

  // ---------------------------------------------------------------------------
  // Charts
  // ---------------------------------------------------------------------------
  function renderCharts(daily) {
    const today = new Date();
    const labels = [], cals = [], counts = [];
    for (let i = 6; i >= 0; i--) {
      const d = new Date(today); d.setDate(today.getDate() - i);
      const ds = d.toISOString().slice(0, 10);
      labels.push(d.toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" }));
      const found = (daily || []).find(x => (x.RecordDate || "").startsWith(ds));
      cals.push(found ? Math.round(found.TotalCalories) : 0);
      counts.push(found ? (found.WorkoutCount || 0) : 0);
    }

    const opts = () => ({
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#5A7A9A" }, grid: { color: "rgba(255,255,255,0.05)" } },
        y: { beginAtZero: true, ticks: { color: "#5A7A9A" }, grid: { color: "rgba(255,255,255,0.05)" } },
      },
    });

    new Chart(document.getElementById("chart-calories"), {
      type: "line",
      data: { labels, datasets: [{
        label: "Calories", data: cals,
        borderColor: "#00D46A", backgroundColor: "rgba(0,212,106,0.18)",
        tension: 0.35, fill: true, borderWidth: 3,
        pointBackgroundColor: "#00D46A", pointRadius: 5,
      }]},
      options: opts(),
    });

    new Chart(document.getElementById("chart-sessions"), {
      type: "bar",
      data: { labels, datasets: [{
        label: "Sessions", data: counts,
        backgroundColor: "rgba(30,144,255,0.6)", borderColor: "#1E90FF",
        borderRadius: 6, borderWidth: 1,
      }]},
      options: opts(),
    });
  }

  // ---------------------------------------------------------------------------
  // History
  // ---------------------------------------------------------------------------
  function renderHistory(items) {
    if (!items || items.length === 0) {
      document.getElementById("history-wrap").innerHTML = Img.emptyState("workout");
      return;
    }
    const tb = document.getElementById("history-body");
    if (!tb) return;
    tb.innerHTML = items.map(s => `
      <tr>
        <td><strong>${escape(s.ExerciseName || "—")}</strong><br><span class="text-muted" style="font-size:0.8rem">${escape(s.Category || "")}</span></td>
        <td>${s.TotalReps}</td>
        <td><span class="badge ${badgeForScore(s.AvgFormScore)}">${Math.round(s.AvgFormScore)}%</span></td>
        <td>${Math.round(s.CaloriesBurned)} cal</td>
        <td class="text-muted">${UI.shortDate(s.StartTime)}</td>
      </tr>
    `).join("");
  }

  // ---------------------------------------------------------------------------
  // Achievements — tính toán client-side dựa trên history + progress
  // ---------------------------------------------------------------------------
  function renderAchievements(sessions, summary) {
    const totalSessions = sessions.length;
    const totalReps     = sessions.reduce((s, x) => s + (x.TotalReps || 0), 0);
    const totalCalories = sessions.reduce((s, x) => s + (x.CaloriesBurned || 0), 0);
    const bestScore     = sessions.reduce((m, x) => Math.max(m, x.AvgFormScore || 0), 0);
    const streak        = summary.current_streak || 0;
    const uniqueExercises = new Set(sessions.map(x => x.ExerciseID)).size;

    const achievements = [
      { id: "first",   icon: "fa-baby",        color: "#00D46A", title: "Bước đầu",       desc: "Hoàn thành buổi tập đầu tiên",       unlocked: totalSessions >= 1,  progress: Math.min(totalSessions, 1), goal: 1 },
      { id: "rookie",  icon: "fa-medal",       color: "#1E90FF", title: "Tân binh",       desc: "Tập đủ 10 buổi",                     unlocked: totalSessions >= 10, progress: Math.min(totalSessions, 10), goal: 10 },
      { id: "veteran", icon: "fa-trophy",      color: "#FFB347", title: "Cựu binh",       desc: "Tập đủ 50 buổi",                     unlocked: totalSessions >= 50, progress: Math.min(totalSessions, 50), goal: 50 },
      { id: "streak",  icon: "fa-bolt",        color: "#FFD93D", title: "Streak 7 ngày",  desc: "Tập liên tiếp 7 ngày",               unlocked: streak >= 7,         progress: Math.min(streak, 7),         goal: 7  },
      { id: "perfect", icon: "fa-star",        color: "#FF6B6B", title: "Hoàn hảo",       desc: "Đạt form score >= 95%",              unlocked: bestScore >= 95,     progress: Math.round(bestScore),       goal: 95, unit: "%" },
      { id: "explore", icon: "fa-compass",     color: "#9775FA", title: "Khám phá",       desc: "Tập đủ 5 loại bài khác nhau",        unlocked: uniqueExercises >= 5, progress: Math.min(uniqueExercises, 5), goal: 5 },
      { id: "burner",  icon: "fa-fire-flame-curved", color: "#FF6B6B", title: "Đốt cháy", desc: "Đốt 1000 calories tổng",            unlocked: totalCalories >= 1000, progress: Math.min(Math.round(totalCalories), 1000), goal: 1000, unit: " cal" },
      { id: "marathon",icon: "fa-person-running", color: "#20C997", title: "Marathon",   desc: "Đạt 1000 reps tổng",                  unlocked: totalReps >= 1000,   progress: Math.min(totalReps, 1000),   goal: 1000 },
    ];

    const unlocked = achievements.filter(a => a.unlocked).length;
    document.getElementById("achievements-count").textContent = `${unlocked} / ${achievements.length}`;
    document.getElementById("achievements-grid").innerHTML = achievements.map(a => {
      const pct = Math.min(100, Math.round((a.progress / a.goal) * 100));
      return `
        <div class="achievement ${a.unlocked ? "achievement-unlocked" : "achievement-locked"}">
          <div class="ach-icon" style="${a.unlocked ? `background:${a.color}22;color:${a.color}` : ""}">
            <i class="fas ${a.icon}"></i>
          </div>
          <div class="ach-body">
            <div class="ach-title">${a.title} ${a.unlocked ? "<i class='fas fa-check-circle' style='color:#00D46A;font-size:0.8em'></i>" : ""}</div>
            <div class="ach-desc text-muted">${a.desc}</div>
            <div class="ach-bar"><div class="ach-bar-fill" style="width:${pct}%; background:${a.color}"></div></div>
            <div class="ach-progress">${a.progress}${a.unit || ""} / ${a.goal}${a.unit || ""}</div>
          </div>
        </div>
      `;
    }).join("");
  }

  function badgeForScore(s) {
    if (s >= 80) return "badge-accent";
    if (s >= 60) return "badge-blue";
    return "badge-warn";
  }
  function escape(s) {
    return String(s).replace(/[&<>'"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));
  }
})();

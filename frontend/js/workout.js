/**
 * Workout library page — list exercises, filter, search, sort, modal detail.
 */
(function () {
  if (!Auth.requireLogin()) return;

  const grid = () => document.getElementById("exercise-grid");
  const state = { category: "all", search: "", sort: "name_asc" };

  document.addEventListener("DOMContentLoaded", () => {
    UI.bindMobileSidebar();
    document.getElementById("nav-logout").addEventListener("click", e => { e.preventDefault(); Auth.logout(); });

    document.querySelectorAll(".filter-chip").forEach(c => {
      c.addEventListener("click", () => {
        document.querySelectorAll(".filter-chip").forEach(x => x.classList.toggle("active", x === c));
        state.category = c.dataset.cat;
        load();
      });
    });

    let sd; document.getElementById("search-input").addEventListener("input", (e) => {
      clearTimeout(sd);
      sd = setTimeout(() => { state.search = e.target.value.trim(); load(); }, 250);
    });
    document.getElementById("sort-select").addEventListener("change", (e) => {
      state.sort = e.target.value; load();
    });

    load();
  });

  async function load() {
    grid().innerHTML = UI.skeletonCards(6);
    try {
      const res = await PoseFitAPI.exercises({
        category: state.category, search: state.search, sort: state.sort
      });
      render(res.data || []);
    } catch (e) {
      grid().innerHTML = `<div class="empty-state"><i class="fas fa-exclamation-triangle"></i><p>${e.message}</p></div>`;
    }
  }

  function render(items) {
    if (!items.length) {
      grid().innerHTML = `<div style="grid-column:1/-1">${Img.emptyState("search", { sub: "Không có bài tập khớp với bộ lọc — thử reset filter" })}</div>`;
      return;
    }
    grid().innerHTML = items.map(ex => `
        <article class="exercise-card" data-id="${ex.ExerciseID}">
          <div class="ex-thumb">${Img.exerciseThumb(ex.Category, ex.Name)}</div>
          <div class="ex-body">
            <div class="ex-name">${escape(ex.Name)}</div>
            <div class="ex-meta">
              <span class="badge badge-blue">${escape(ex.Category)}</span>
              <span>${UI.stars(ex.DifficultyLevel)}</span>
            </div>
            <div class="ex-meta">
              <span><i class="fas fa-bullseye"></i> ${escape(ex.TargetMuscle || "—")}</span>
              <span><i class="fas fa-fire text-accent"></i> ${ex.CaloriesPerRep} cal/rep</span>
            </div>
            <a class="ex-cta" data-detail="${ex.ExerciseID}">Xem chi tiết</a>
          </div>
        </article>
      `).join("");

    grid().querySelectorAll("[data-detail]").forEach(b => {
      b.addEventListener("click", (e) => {
        e.stopPropagation();
        showDetail(parseInt(b.dataset.detail));
      });
    });
    grid().querySelectorAll(".exercise-card").forEach(c => {
      c.addEventListener("click", () => showDetail(parseInt(c.dataset.id)));
    });
  }

  async function showDetail(id) {
    let ex;
    try { const r = await PoseFitAPI.exercise(id); ex = r.data; }
    catch (e) { return UI.toast(e.message, "error"); }

    const html = `
      <button class="modal-close" data-close>&times;</button>
      <h2 style="color:var(--color-text);margin-bottom:8px">${escape(ex.Name)}</h2>
      <div class="meta-row">
        <span class="badge badge-blue">${escape(ex.Category)}</span>
        <span>${UI.stars(ex.DifficultyLevel)}</span>
        <span class="text-muted"><i class="fas fa-bullseye"></i> ${escape(ex.TargetMuscle || "")}</span>
        <span class="text-accent"><i class="fas fa-fire"></i> ${ex.CaloriesPerRep} cal/rep</span>
      </div>
      <div class="ex-modal-thumb">${Img.exerciseThumb(ex.Category, ex.Name)}</div>
      <p style="color:var(--color-muted);margin-bottom:12px">${escape(ex.Description || "")}</p>
      <div class="instructions"><strong>📋 Hướng dẫn:</strong><br>${escape(ex.Instructions || "")}</div>
      <a href="pose-session.html?id=${ex.ExerciseID}" class="btn btn-primary btn-lg btn-block">
        <i class="fas fa-play"></i> Bắt đầu tập với AI
      </a>
    `;
    UI.openModal(html, { onMount: (m) => m.classList.add("ex-modal") });
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));
  }
})();

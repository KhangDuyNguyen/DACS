/**
 * Profile page — load /me, edit info, edit health, change password.
 * BMI calculation client-side: BMI = weight(kg) / (height(m))^2
 */
(function () {
  if (!Auth.requireLogin()) return;

  let me = null;

  document.addEventListener("DOMContentLoaded", async () => {
    UI.bindMobileSidebar();
    document.getElementById("nav-logout").addEventListener("click", e => { e.preventDefault(); Auth.logout(); });

    // Tab switcher
    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b === btn));
        const tab = btn.dataset.tab;
        document.querySelectorAll(".tab-pane").forEach(p => p.classList.toggle("active", p.dataset.pane === tab));
      });
    });

    // Live BMI preview khi user gõ height/weight
    const formHealth = document.getElementById("form-health");
    formHealth.querySelector("input[name=height]").addEventListener("input", livePreview);
    formHealth.querySelector("input[name=weight]").addEventListener("input", livePreview);

    document.getElementById("form-info").addEventListener("submit", saveInfo);
    formHealth.addEventListener("submit", saveHealth);
    document.getElementById("form-security").addEventListener("submit", changePassword);

    await loadMe();
  });

  async function loadMe() {
    try {
      const res = await PoseFitAPI.me();
      me = res.data;
      renderHero(me);
      fillForms(me);
      renderBmi(me.Height, me.LatestWeight);
    } catch (e) {
      UI.toast("Không tải được thông tin: " + e.message, "error");
      document.getElementById("profile-hero").innerHTML = Img.emptyState("error");
    }
  }

  function renderHero(u) {
    const dispName = u.FullName || u.Username;
    const wh = (u.Height && u.LatestWeight) ? `${u.Height}cm · ${u.LatestWeight}kg` : "Chưa cập nhật chỉ số";
    document.getElementById("profile-hero").innerHTML = `
      <div class="ph-avatar">${Img.avatar(dispName, 96, { avatarUrl: u.AvatarURL })}</div>
      <h2 class="ph-name">${escape(dispName)}</h2>
      <div class="ph-meta">
        <span class="badge ${u.Role === "Admin" ? "badge-warn" : "badge-accent"}">${u.Role}</span>
        <span class="text-muted"><i class="fas fa-envelope"></i> ${escape(u.Email)}</span>
      </div>
      <div class="ph-meta">
        <span class="text-muted"><i class="fas fa-ruler-vertical"></i> ${wh}</span>
        ${u.Gender ? `<span class="text-muted"><i class="fas fa-venus-mars"></i> ${genderLabel(u.Gender)}</span>` : ""}
      </div>
    `;
  }

  function fillForms(u) {
    const f1 = document.getElementById("form-info");
    f1.querySelector("[name=username]").value  = u.Username || "";
    f1.querySelector("[name=email]").value     = u.Email || "";
    f1.querySelector("[name=full_name]").value = u.FullName || "";
    f1.querySelector("[name=avatar_url]").value= u.AvatarURL || "";

    const f2 = document.getElementById("form-health");
    f2.querySelector("[name=height]").value = u.Height ?? "";
    f2.querySelector("[name=weight]").value = u.LatestWeight ?? "";
    f2.querySelector("[name=date_of_birth]").value = (u.DateOfBirth || "").slice(0, 10);
    f2.querySelector("[name=gender]").value = u.Gender || "";
  }

  // ---------------------------------------------------------------------------
  // BMI render
  // ---------------------------------------------------------------------------
  function calcBmi(h, w) {
    if (!h || !w || h <= 0 || w <= 0) return null;
    const m = h / 100;
    return w / (m * m);
  }

  function bmiCategory(bmi) {
    if (bmi == null) return { label: "Chưa có",     class: "",            help: "Nhập chiều cao & cân nặng để tính BMI.", pct: 0 };
    if (bmi < 18.5)  return { label: "Thiếu cân",  class: "badge-blue",   help: "Nên tăng cân lành mạnh — tăng calories + protein.", pct: 12 };
    if (bmi < 25)    return { label: "Bình thường",class: "badge-accent", help: "Tuyệt vời! Duy trì lối sống năng động.", pct: 35 };
    if (bmi < 30)    return { label: "Thừa cân",   class: "badge-warn",   help: "Tập đều + giảm calo dư để về vùng khoẻ.", pct: 65 };
    return                  { label: "Béo phì",   class: "badge-danger", help: "Khuyên gặp chuyên gia dinh dưỡng để có lộ trình an toàn.", pct: 90 };
  }

  function renderBmi(h, w) {
    const bmi = calcBmi(h, w);
    const cat = bmiCategory(bmi);
    document.getElementById("bmi-value").textContent = bmi == null ? "—" : bmi.toFixed(1);
    const badge = document.getElementById("bmi-badge");
    badge.textContent = cat.label;
    badge.className = "badge " + cat.class;
    document.getElementById("bmi-help").textContent = cat.help;
    const mark = document.getElementById("bmi-mark");
    mark.style.left = (bmi == null ? 0 : Math.min(98, Math.max(2, mapBmiToPct(bmi)))) + "%";
    mark.style.opacity = bmi == null ? 0 : 1;
  }

  function mapBmiToPct(bmi) {
    // 15 → 0%, 40 → 100%
    return ((bmi - 15) / (40 - 15)) * 100;
  }

  function livePreview() {
    const f2 = document.getElementById("form-health");
    const h = parseFloat(f2.querySelector("[name=height]").value);
    const w = parseFloat(f2.querySelector("[name=weight]").value);
    const bmi = calcBmi(h, w);
    const preview = document.getElementById("bmi-preview");
    if (bmi != null) {
      const cat = bmiCategory(bmi);
      preview.innerHTML = `<i class="fas fa-circle-check text-accent"></i>
        BMI dự kiến: <strong>${bmi.toFixed(1)}</strong> — ${cat.label}`;
    }
  }

  // ---------------------------------------------------------------------------
  // Save handlers
  // ---------------------------------------------------------------------------
  async function saveInfo(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = {
      full_name: (fd.get("full_name") || "").trim() || null,
      avatar_url: (fd.get("avatar_url") || "").trim() || null,
    };
    const btn = withLoading(e.target);
    try {
      const r = await PoseFitAPI.updateProfile(payload);
      // Cập nhật localStorage user
      const u = Auth.getUser() || {};
      u.full_name = r.data.FullName;
      u.avatar_url = r.data.AvatarURL;
      Auth.setSession(localStorage.getItem("posefit_token"), u);
      UI.toast("Đã lưu thông tin");
      await loadMe();
    } catch (err) {
      UI.toast(err.message, "error");
    } finally {
      btn.restore();
    }
  }

  async function saveHealth(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = {
      height: parseFloat(fd.get("height")) || null,
      weight: parseFloat(fd.get("weight")) || null,
      date_of_birth: (fd.get("date_of_birth") || "").trim() || null,
      gender: (fd.get("gender") || "").trim() || null,
    };
    const btn = withLoading(e.target);
    try {
      await PoseFitAPI.updateProfile(payload);
      UI.toast("Đã lưu chỉ số sức khoẻ");
      await loadMe();
    } catch (err) {
      UI.toast(err.message, "error");
    } finally {
      btn.restore();
    }
  }

  async function changePassword(e) {
    e.preventDefault();
    e.target.querySelectorAll(".form-error").forEach(el => el.textContent = "");
    const fd = new FormData(e.target);
    const cur = fd.get("current_password");
    const np  = fd.get("new_password");
    const cf  = fd.get("confirm");
    if (!cur)                                             return showErr("current_password", "Nhập mật khẩu hiện tại");
    if (!np || np.length < 6)                             return showErr("new_password", "Mật khẩu mới >= 6 ký tự");
    if (np.match(/^[a-zA-Z]+$/) || np.match(/^\d+$/))     return showErr("new_password", "Mật khẩu cần cả chữ và số");
    if (cur === np)                                       return showErr("new_password", "Mật khẩu mới không được trùng cái cũ");
    if (np !== cf)                                        return showErr("confirm", "Xác nhận không khớp");

    const btn = withLoading(e.target);
    try {
      await PoseFitAPI.changePassword({ current_password: cur, new_password: np });
      UI.toast("Đổi mật khẩu thành công");
      e.target.reset();
    } catch (err) {
      const msg = err.message || "Có lỗi";
      if (msg.toLowerCase().includes("hiện tại")) showErr("current_password", msg);
      else if (msg.toLowerCase().includes("trùng")) showErr("new_password", msg);
      else UI.toast(msg, "error");
    } finally {
      btn.restore();
    }

    function showErr(field, msg) {
      const el = e.target.querySelector(`[data-err="${field}"]`);
      if (el) el.textContent = msg;
    }
  }

  // ---------------------------------------------------------------------------
  // Helpers
  // ---------------------------------------------------------------------------
  function withLoading(form) {
    const btn = form.querySelector("button[type=submit]");
    const orig = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Đang lưu...';
    return { restore: () => { btn.disabled = false; btn.innerHTML = orig; } };
  }

  function genderLabel(g) {
    return ({ Male: "Nam", Female: "Nữ", Other: "Khác" })[g] || g;
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g,
      c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));
  }
})();

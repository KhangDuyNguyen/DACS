/**
 * Pose session — webcam → frame mỗi 200ms → backend MediaPipe → vẽ skeleton + đếm rep.
 *
 * UX features:
 *  - Countdown 3-2-1-GO trước khi bắt đầu đếm rep
 *  - Body detection badge ("Đã thấy bạn" / "Không thấy người")
 *  - Dummy mode banner (cảnh báo khi backend không có MediaPipe)
 *  - Rep flash animation khi đếm được rep mới
 *  - Framing guide silhouette khi chưa thấy người
 */
(function () {
  if (!Auth.requireLogin()) return;

  const params = new URLSearchParams(location.search);
  const exerciseId = parseInt(params.get("id") || "1");

  const $ = (id) => document.getElementById(id);
  const video   = () => $("cam");
  const canvas  = () => $("overlay");
  const status  = () => $("cam-status");

  let stream = null;
  let exercise = null;
  let exerciseKey = "squat";
  let timer = null;
  let captureTimer = null;
  let secondsElapsed = 0;
  let poseState = {};
  let lastResult = { rep_count: 0, pose_score: 0 };
  let busy = false;
  let workCanvas;
  let saved = false;

  // UX states
  let countdownActive = true;   // chặn rep counting cho đến khi GO
  let lastRepCount = 0;         // dùng cho flash animation
  let bodyDetected = false;     // dùng cho framing guide
  let dummyWarned = false;      // chỉ show dummy banner 1 lần
  let repLogs = [];             // Giai đoạn 3 — collect angles per rep, submit cuối session

  // Skeleton edges (theo MediaPipe Pose 33-điểm)
  const EDGES = [
    [11,12],[11,13],[13,15],[12,14],[14,16],
    [11,23],[12,24],[23,24],
    [23,25],[25,27],[27,29],[27,31],[29,31],
    [24,26],[26,28],[28,30],[28,32],[30,32]
  ];

  document.addEventListener("DOMContentLoaded", async () => {
    $("end-btn").addEventListener("click", endSession);
    $("dummy-banner-close").addEventListener("click", () => {
      $("dummy-banner").classList.add("hidden");
    });

    // Giai đoạn 4 — voice toggle + tutorial button
    setupVoiceButton();
    $("tutorial-btn").addEventListener("click", () => {
      if (exercise) showTutorial(exercise, true);
    });

    workCanvas = document.createElement("canvas");
    workCanvas.width = 320; workCanvas.height = 240;

    try {
      const r = await PoseFitAPI.exercise(exerciseId);
      exercise = r.data;
      exerciseKey = mapExerciseKey(exercise.Category);
      $("ex-name").textContent = exercise.Name;
      $("ex-meta").innerHTML =
        `<span class="badge badge-blue">${escape(exercise.Category)}</span> · ${UI.stars(exercise.DifficultyLevel)} · <i class="fas fa-fire text-accent"></i> ${exercise.CaloriesPerRep} cal/rep`;

      // Giai đoạn 4 — show tutorial modal lần đầu (nếu có VideoURL + chưa xem)
      const tutorialKey = `posefit_tutorial_seen_${exerciseId}`;
      if (exercise.VideoURL && !localStorage.getItem(tutorialKey)) {
        showTutorial(exercise, false);
        localStorage.setItem(tutorialKey, "1");
      }

      // Render thumbnail + tips theo category
      if (window.Img) {
        $("ex-illu").innerHTML = Img.exerciseThumb(exercise.Category, exercise.Name);
      }
      $("ex-tips").innerHTML = renderTips(exercise.Category);
    } catch (e) {
      $("ex-name").textContent = "Bài tập #" + exerciseId;
    }

    await startCamera();
  });

  function renderTips(category) {
    const TIPS = {
      "Squat": [
        "Hai chân rộng bằng vai, mũi chân hơi xoay ra ngoài",
        "Hạ xuống đến khi đùi song song mặt sàn",
        "Đầu gối KHÔNG vượt quá mũi chân",
        "Lưng giữ thẳng, ngực mở",
      ],
      "Push-up": [
        "Tay rộng hơn vai một chút",
        "Cơ thể tạo đường thẳng từ đầu đến gót",
        "Hạ xuống đến khi khuỷu tay 90°",
        "Siết core, không để hông võng",
      ],
      "Plank": [
        "Khuỷu tay thẳng dưới vai",
        "Cơ thể thẳng từ đầu đến gót chân",
        "Siết bụng, mông hơi gồng",
        "Thở đều, đừng nín thở",
      ],
      "Cardio": [
        "Khởi động nhẹ trước khi vào bài",
        "Giữ nhịp tim ổn định",
        "Hít thở đều bằng mũi và miệng",
      ],
      "Core": [
        "Siết bụng dưới trong suốt bài",
        "Không kéo cổ — dùng cơ bụng đẩy lên",
        "Chuyển động chậm, kiểm soát",
      ],
    };
    const tips = TIPS[category] || ["Tập trung vào tư thế hơn là số lượng", "Hít thở đều"];
    return `
      <div class="ex-tips-inner">
        <h4>💡 Lưu ý</h4>
        <ul>${tips.map(t => `<li>${escape(t)}</li>`).join("")}</ul>
      </div>
    `;
  }

  function mapExerciseKey(cat) {
    const c = (cat || "").toLowerCase();
    if (c.includes("push")) return "push-up";
    if (c.includes("plank")) return "plank";
    return "squat";
  }

  async function startCamera() {
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, facingMode: "user" }, audio: false
      });
      video().srcObject = stream;
      await new Promise(r => video().onloadedmetadata = r);
      resizeOverlay();
      window.addEventListener("resize", resizeOverlay);
      status().classList.add("hidden");

      // Bắt đầu capture ngay (để vẽ skeleton + body detect trong lúc countdown)
      startCapture();

      // Countdown 3-2-1-GO, sau đó mới bắt đầu đếm rep + timer
      showCountdown(3, () => {
        countdownActive = false;
        poseState = {};
        lastRepCount = 0;
        lastResult = { rep_count: 0, pose_score: 0 };
        $("feedback-text").textContent = "Bắt đầu! Tập với tốc độ vừa phải.";
        startTimer();
      });
    } catch (e) {
      showCameraError(e);
    }
  }

  function showCameraError(e) {
    const name = (e && e.name) || "";
    const msg  = (e && e.message) || "";
    let title, hint, steps;

    // Phân loại lỗi theo DOMException name
    if (name === "NotAllowedError" || /denied|dismissed|permission/i.test(msg)) {
      title = "Browser đã chặn quyền camera";
      hint  = "Mày cần cấp quyền lại trong trình duyệt";
      steps = [
        "Click vào biểu tượng <b>🔒 ổ khóa / camera</b> ở thanh địa chỉ (bên trái URL)",
        "Đặt mục <b>Camera</b> thành <b>Allow</b> (Cho phép)",
        "Bấm <b>Thử lại</b> bên dưới hoặc reload trang (F5)",
      ];
    } else if (name === "NotReadableError" || name === "TrackStartError" || /in use|busy|read/i.test(msg)) {
      title = "Camera đang bị app khác dùng";
      hint  = "Một app khác đang chiếm webcam. Đóng app đó rồi quay lại.";
      steps = [
        "Đóng các app khác (Zoom, Teams, OBS, Skype) đang dùng webcam",
        "Đóng các tab browser khác đang gọi camera",
        "Bấm <b>Thử lại</b> bên dưới",
      ];
    } else if (name === "NotFoundError" || /no.*camera|device/i.test(msg)) {
      title = "Không tìm thấy camera nào";
      hint  = "Kiểm tra webcam có cắm/bật chưa";
      steps = [
        "Đảm bảo webcam đã cắm USB hoặc bật trên laptop",
        "Vào <b>Settings → Privacy & Security → Camera</b> (Windows) bật camera cho browser",
        "Reload trang",
      ];
    } else {
      title = "Không truy cập được camera";
      hint  = msg || "Lỗi không xác định";
      steps = [
        "Đảm bảo đang chạy trên <b>localhost</b> hoặc <b>HTTPS</b> (camera không bật trên http://IP)",
        "Reload trang và cấp quyền khi browser hỏi",
      ];
    }

    status().classList.add("error");
    status().innerHTML = `
      <div class="cam-err-card">
        <i class="fas fa-video-slash cam-err-icon"></i>
        <h3 class="cam-err-title">${escape(title)}</h3>
        <p class="cam-err-hint">${hint}</p>
        <ol class="cam-err-steps">
          ${steps.map(s => `<li>${s}</li>`).join("")}
        </ol>
        <div class="flex gap-2 justify-center mt-2">
          <button class="btn btn-primary" onclick="location.reload()"><i class="fas fa-rotate-right"></i> Thử lại</button>
          <a class="btn btn-secondary" href="workout.html"><i class="fas fa-arrow-left"></i> Quay lại bài tập</a>
        </div>
      </div>
    `;
  }

  function resizeOverlay() {
    const c = canvas();
    c.width = video().clientWidth || 640;
    c.height = video().clientHeight || 480;
  }

  // ---------------------------------------------------------------------------
  // Countdown 3-2-1-GO
  // ---------------------------------------------------------------------------
  function showCountdown(seconds, onDone) {
    const overlay = $("countdown-overlay");
    const numEl = $("countdown-num");
    overlay.classList.remove("hidden");

    let count = seconds;
    paintNum(count);

    const tick = setInterval(() => {
      count -= 1;
      if (count > 0) {
        paintNum(count);
      } else if (count === 0) {
        numEl.classList.remove("anim", "go");
        void numEl.offsetWidth;
        numEl.textContent = "GO!";
        numEl.classList.add("anim", "go");
      } else {
        clearInterval(tick);
        overlay.classList.add("hidden");
        if (onDone) onDone();
      }
    }, 900);

    function paintNum(n) {
      numEl.classList.remove("anim", "go");
      void numEl.offsetWidth;  // force reflow để restart animation
      numEl.textContent = String(n);
      numEl.classList.add("anim");
    }
  }

  function startTimer() {
    timer = setInterval(() => {
      secondsElapsed += 1;
      const m = Math.floor(secondsElapsed / 60);
      const s = secondsElapsed % 60;
      $("time-count").textContent = `${m}:${s.toString().padStart(2, "0")}`;
    }, 1000);
  }

  function startCapture() {
    captureTimer = setInterval(captureFrame, 200); // 5 FPS
  }

  // ---------------------------------------------------------------------------
  // Frame capture & analyze
  // ---------------------------------------------------------------------------
  async function captureFrame() {
    if (busy) return;
    busy = true;
    try {
      const ctx = workCanvas.getContext("2d");
      ctx.drawImage(video(), 0, 0, workCanvas.width, workCanvas.height);
      const dataUrl = workCanvas.toDataURL("image/jpeg", 0.5);

      // Trong lúc countdown: gửi state rỗng để backend không tích lũy rep
      const stateToSend = countdownActive ? {} : poseState;
      const res = await PoseFitAPI.analyze(dataUrl, exerciseKey, stateToSend);
      const data = res.data;

      // Dummy mode banner — show 1 lần
      if (!dummyWarned && data.mode && data.mode !== "live") {
        $("dummy-banner").classList.remove("hidden");
        dummyWarned = true;
      }

      // Mode label luôn cập nhật
      $("mode-text").textContent =
        data.mode === "live" ? "MediaPipe (live)" : "Dummy (offline)";

      // Body detection badge
      updateBodyBadge(data.keypoints || [], data.mode);

      // Skeleton draw (kèm framing guide khi chưa thấy người)
      drawSkeleton(data.keypoints || []);

      // Trong lúc countdown, KHÔNG cập nhật rep / score / feedback
      if (!countdownActive) {
        poseState = data.state || {};
        const newRepCount = data.rep_count || 0;
        if (newRepCount > lastRepCount) {
          flashRep();
          // Giai đoạn 4 — voice đọc số rep
          if (window.Voice) Voice.countRep(newRepCount);
          // Giai đoạn 3 — log angles cho rep vừa hoàn thành
          repLogs.push({
            rep_number: newRepCount,
            pose_score: data.pose_score || 0,
            joint_angles: data.angles || {},
            feedback_note: data.feedback || null,
          });
        }
        lastRepCount = newRepCount;
        lastResult = data;
        updatePanel(data);

        // Giai đoạn 4 — voice cảnh báo form sai (severity=warn)
        if (window.Voice && Array.isArray(data.feedback_issues)) {
          const warns = data.feedback_issues.filter(i => i.severity === "warn");
          if (warns.length) Voice.warn(warns[0].message);
        }
      }
    } catch (e) {
      console.warn("analyze err", e.message);
    } finally {
      busy = false;
    }
  }

  // ---------------------------------------------------------------------------
  // Body detection badge
  // ---------------------------------------------------------------------------
  function updateBodyBadge(kps, mode) {
    const badge = $("body-badge");
    if (!badge) return;

    // Đếm số keypoint có visibility >= 0.5
    let visible = 0;
    if (kps && kps.length) {
      for (const p of kps) {
        if ((p.visibility || 0) >= 0.5) visible++;
      }
    }

    // Trong dummy mode, keypoints là fake (đứng giữa khung) → coi như chưa thấy thật
    const found = mode === "live" ? visible >= 12 : false;
    bodyDetected = found;

    if (found) {
      badge.className = "cam-badge ok";
      badge.innerHTML = `<i class="fas fa-circle-check"></i> <span>Đã thấy bạn (${visible}/33)</span>`;
    } else if (mode !== "live") {
      badge.className = "cam-badge muted";
      badge.innerHTML = `<i class="fas fa-robot"></i> <span>Dummy mode</span>`;
    } else {
      badge.className = "cam-badge warn";
      badge.innerHTML = `<i class="fas fa-triangle-exclamation"></i> <span>Chưa thấy người — lùi xa hơn</span>`;
    }
  }

  // ---------------------------------------------------------------------------
  // Skeleton + framing guide
  // ---------------------------------------------------------------------------
  function drawSkeleton(kps) {
    const c = canvas();
    const ctx = c.getContext("2d");
    const W = c.width, H = c.height;
    ctx.clearRect(0, 0, W, H);

    // Mirror để khớp với webcam selfie
    ctx.save();
    ctx.translate(W, 0);
    ctx.scale(-1, 1);

    // Nếu chưa thấy người (kp rỗng hoặc tất cả visibility thấp) → vẽ silhouette guide
    if (!bodyDetected) {
      drawFramingGuide(ctx, W, H);
    }

    if (kps && kps.length) {
      ctx.strokeStyle = bodyDetected ? "rgba(0, 212, 106, 0.9)" : "rgba(255, 255, 255, 0.6)";
      ctx.lineWidth = 3;
      EDGES.forEach(([a, b]) => {
        const pa = kps[a], pb = kps[b];
        if (!pa || !pb) return;
        if ((pa.visibility || 1) < 0.3 || (pb.visibility || 1) < 0.3) return;
        ctx.beginPath();
        ctx.moveTo(pa.x * W, pa.y * H);
        ctx.lineTo(pb.x * W, pb.y * H);
        ctx.stroke();
      });
      ctx.fillStyle = bodyDetected ? "#00D46A" : "rgba(255,255,255,0.7)";
      kps.forEach(p => {
        if ((p.visibility || 1) < 0.3) return;
        ctx.beginPath();
        ctx.arc(p.x * W, p.y * H, 5, 0, Math.PI * 2);
        ctx.fill();
      });
    }
    ctx.restore();
  }

  function drawFramingGuide(ctx, W, H) {
    // Silhouette mờ cho user biết đứng vào đâu
    ctx.save();
    ctx.strokeStyle = "rgba(0, 212, 106, 0.4)";
    ctx.lineWidth = 2;
    ctx.setLineDash([10, 8]);

    const cx = W / 2;
    const headR = H * 0.07;

    // Đầu
    ctx.beginPath();
    ctx.arc(cx, H * 0.18, headR, 0, Math.PI * 2);
    ctx.stroke();

    // Cổ
    ctx.beginPath();
    ctx.moveTo(cx, H * 0.18 + headR);
    ctx.lineTo(cx, H * 0.27);
    ctx.stroke();

    // Vai → hông (thân)
    ctx.beginPath();
    ctx.moveTo(cx - W * 0.13, H * 0.28);
    ctx.lineTo(cx + W * 0.13, H * 0.28);
    ctx.lineTo(cx + W * 0.10, H * 0.62);
    ctx.lineTo(cx - W * 0.10, H * 0.62);
    ctx.closePath();
    ctx.stroke();

    // Tay
    ctx.beginPath();
    ctx.moveTo(cx - W * 0.13, H * 0.30);
    ctx.lineTo(cx - W * 0.18, H * 0.55);
    ctx.moveTo(cx + W * 0.13, H * 0.30);
    ctx.lineTo(cx + W * 0.18, H * 0.55);
    ctx.stroke();

    // Chân
    ctx.beginPath();
    ctx.moveTo(cx - W * 0.07, H * 0.62);
    ctx.lineTo(cx - W * 0.10, H * 0.94);
    ctx.moveTo(cx + W * 0.07, H * 0.62);
    ctx.lineTo(cx + W * 0.10, H * 0.94);
    ctx.stroke();

    ctx.setLineDash([]);
    ctx.restore();
  }

  // ---------------------------------------------------------------------------
  // Panel update + rep flash
  // ---------------------------------------------------------------------------
  function updatePanel(data) {
    const cal = (exercise && exercise.CaloriesPerRep)
      ? Math.round(data.rep_count * exercise.CaloriesPerRep) : data.rep_count * 0.4;
    $("rep-count").textContent  = data.rep_count;
    $("cal-count").textContent  = Math.round(cal);
    $("score-fill").style.width = data.pose_score + "%";
    $("score-value").textContent= Math.round(data.pose_score);
    $("feedback-text").textContent = data.feedback || "—";
  }

  function flashRep() {
    const el = $("rep-count");
    el.classList.remove("flash");
    void el.offsetWidth; // restart animation
    el.classList.add("flash");
  }

  // ---------------------------------------------------------------------------
  // End session
  // ---------------------------------------------------------------------------
  function endSession() {
    if (saved) return;
    saved = true;
    if (captureTimer) clearInterval(captureTimer);
    if (timer)        clearInterval(timer);
    if (stream) stream.getTracks().forEach(t => t.stop());

    const reps = lastResult.rep_count || 0;
    const score = Math.round(lastResult.pose_score || 0);
    const cal = exercise && exercise.CaloriesPerRep ? reps * exercise.CaloriesPerRep : reps * 0.4;
    const minutes = Math.max(0.1, secondsElapsed / 60);

    PoseFitAPI.createSession({
      exercise_id: exerciseId,
      total_reps: reps,
      avg_form_score: score,
      calories_burned: Math.round(cal),
      duration_minutes: minutes,
      notes: null,
      // Giai đoạn 3 — gửi rep_logs để backend ghi PoseRepLogs.JointAngles
      rep_logs: repLogs.length > 0 ? repLogs : null,
    }).then(() => UI.toast("Đã lưu buổi tập"))
      .catch((e) => UI.toast("Không lưu được: " + e.message, "error"))
      .finally(() => showSummary(reps, score, cal, minutes));
  }

  function showSummary(reps, score, cal, minutes) {
    const html = `
      <h2 style="color:var(--color-accent);text-align:center"><i class="fas fa-trophy"></i> Hoàn thành!</h2>
      <p class="text-center text-muted mb-3">${exercise ? escape(exercise.Name) : "Buổi tập"}</p>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:20px">
        <div class="card text-center"><span class="text-muted">Reps</span><div style="font-size:2rem;font-weight:800" class="text-accent">${reps}</div></div>
        <div class="card text-center"><span class="text-muted">Form Score</span><div style="font-size:2rem;font-weight:800" class="text-blue">${score}%</div></div>
        <div class="card text-center"><span class="text-muted">Calories</span><div style="font-size:2rem;font-weight:800">${Math.round(cal)}</div></div>
        <div class="card text-center"><span class="text-muted">Thời gian</span><div style="font-size:2rem;font-weight:800">${minutes.toFixed(1)} ph</div></div>
      </div>
      <div class="flex gap-2" style="flex-direction:column">
        <a href="dashboard.html" class="btn btn-primary btn-block btn-lg">Về Dashboard</a>
        <a href="workout.html" class="btn btn-secondary btn-block">Tập bài khác</a>
      </div>
    `;
    UI.openModal(html, { closeOnBackdrop: false });
  }

  function escape(s) {
    return String(s == null ? "" : s).replace(/[&<>'"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));
  }

  // ---------------------------------------------------------------------------
  // Giai đoạn 4 — Voice toggle + Tutorial video modal
  // ---------------------------------------------------------------------------
  function setupVoiceButton() {
    const btn = $("voice-btn");
    if (!btn || !window.Voice) return;
    function refresh() {
      const on = Voice.enabled;
      btn.innerHTML = on
        ? '<i class="fas fa-volume-high"></i>'
        : '<i class="fas fa-volume-mute"></i>';
      btn.classList.toggle("voice-on", on);
      btn.title = on ? "Đang bật giọng nói (click tắt)" : "Bật giọng nói";
    }
    btn.addEventListener("click", () => {
      Voice.toggle();
      refresh();
    });
    refresh();
  }

  function showTutorial(ex, manual) {
    const url = ex.VideoURL;
    if (!url) {
      if (manual) UI.toast("Bài này chưa có video hướng dẫn", "warn");
      return;
    }
    const html = `
      <button class="modal-close" data-close>&times;</button>
      <h2><i class="fas fa-circle-play text-accent"></i> ${escape(ex.Name)} — Hướng dẫn</h2>
      <p class="text-muted mb-2">${escape(ex.Instructions || "Xem video để nắm tư thế chuẩn trước khi bắt đầu.")}</p>
      <div class="tutorial-video">
        <iframe src="${escape(url)}" frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowfullscreen></iframe>
      </div>
      <div class="flex gap-2 mt-3" style="flex-direction:column">
        <button class="btn btn-primary btn-block btn-lg" data-close>
          <i class="fas fa-play"></i> Đã hiểu — Bắt đầu tập
        </button>
      </div>
    `;
    UI.openModal(html);
  }
})();

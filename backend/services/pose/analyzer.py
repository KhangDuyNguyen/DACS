"""
Pose analyzer — orchestrate loader + geometry + counters + form_check.

Public: `analyze_frame(b64, exercise, state)` — entry point từ router.

Giai đoạn 4: thêm Lunge + Bicep curl + form_issues chi tiết.
"""
from __future__ import annotations

from . import loader
from .geometry import angle, decode_b64_image
from .counters import count
from .form_check import check_form

# MediaPipe Pose 33-point indexes
_L_HIP, _L_KNEE, _L_ANK = 23, 25, 27
_R_HIP, _R_KNEE, _R_ANK = 24, 26, 28
_L_SHO, _L_ELB, _L_WRI = 11, 13, 15
_R_SHO, _R_ELB, _R_WRI = 12, 14, 16


def _detect_landmarks(img_bgr) -> list[dict]:
    """Trả list 33 dict {x,y,z,visibility} hoặc [] nếu không có người."""
    import cv2
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    if loader.MP_MODE == "legacy":
        res = loader.detector_legacy().process(rgb)
        if not res.pose_landmarks:
            return []
        return [
            {"x": p.x, "y": p.y, "z": p.z, "visibility": p.visibility}
            for p in res.pose_landmarks.landmark
        ]

    if loader.MP_MODE == "tasks":
        import mediapipe as mp
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        res = loader.detector_tasks().detect(mp_image)
        if not res.pose_landmarks or not res.pose_landmarks[0]:
            return []
        landmarks = res.pose_landmarks[0]
        return [
            {
                "x": p.x, "y": p.y, "z": p.z,
                "visibility": getattr(p, "visibility", 0.9) or 0.9,
            }
            for p in landmarks
        ]
    return []


def _dummy_response(state: dict) -> dict:
    """Khi MediaPipe không khả dụng — trả response giả lập."""
    cnt = state.get("frames", 0) + 1
    state["frames"] = cnt
    reps = cnt // 15
    score = 75 + (cnt % 25)
    reason = loader.MP_ERROR or "Mediapipe chưa cài"
    return {
        "keypoints": [{"x": 0.5, "y": 0.5, "z": 0, "visibility": 0.8} for _ in range(33)],
        "rep_count": reps,
        "pose_score": float(score),
        "feedback": f"[Dummy] {reason}",
        "feedback_issues": [],
        "angles": {"left_knee": 120.0, "right_knee": 122.0},
        "state": state,
        "mode": "dummy",
        "mp_error": loader.MP_ERROR,
    }


def _pick_dispatch_angle(exercise: str, angles: dict) -> float:
    """Chọn góc đại diện cho counter dispatch theo bài tập."""
    e = (exercise or "squat").lower()
    if e == "squat":
        return (angles["left_knee"] + angles["right_knee"]) / 2
    if e in ("push-up", "pushup", "push_up"):
        return (angles["left_elbow"] + angles["right_elbow"]) / 2
    if e == "plank":
        return angles["hip_line"]
    if e == "lunge":
        # Lấy gối nhỏ hơn (chân đang ở vị trí "trước" — bend nhiều hơn)
        return min(angles["left_knee"], angles["right_knee"])
    if e in ("bicep-curl", "bicep_curl", "bicepcurl"):
        return (angles["left_elbow"] + angles["right_elbow"]) / 2
    return 0.0


def analyze_frame(b64_frame: str, exercise: str, state: dict) -> dict:
    """Xử lý 1 frame, trả keypoints + rep + feedback + score + form_issues."""
    exercise = (exercise or "squat").lower()
    state = dict(state or {})

    if not loader.MP_AVAILABLE:
        return _dummy_response(state)

    img = decode_b64_image(b64_frame)
    kps = _detect_landmarks(img)

    if not kps:
        return {
            "keypoints": [],
            "rep_count": state.get("reps", 0),
            "pose_score": 0.0,
            "feedback": "Không phát hiện người",
            "feedback_issues": [],
            "angles": {},
            "state": state,
            "mode": "live",
            "engine": loader.MP_MODE,
        }

    def pt(i): return (kps[i]["x"], kps[i]["y"])

    angles = {
        "left_knee":  angle(pt(_L_HIP), pt(_L_KNEE), pt(_L_ANK)),
        "right_knee": angle(pt(_R_HIP), pt(_R_KNEE), pt(_R_ANK)),
        "left_elbow": angle(pt(_L_SHO), pt(_L_ELB), pt(_L_WRI)),
        "right_elbow":angle(pt(_R_SHO), pt(_R_ELB), pt(_R_WRI)),
        "hip_line":   angle(pt(_L_SHO), pt(_L_HIP), pt(_L_KNEE)),
    }

    ang = _pick_dispatch_angle(exercise, angles)
    reps, feedback, score = count(exercise, ang, state)

    # Giai đoạn 4 — phát hiện form issues chi tiết
    issues = check_form(exercise, kps, angles)

    return {
        "keypoints": kps,
        "rep_count": reps,
        "pose_score": float(score),
        "feedback": feedback,                 # primary, backward compat
        "feedback_issues": issues,            # NEW — list[{issue, severity, message}]
        "angles": angles,
        "state": state,
        "mode": "live",
        "engine": loader.MP_MODE,
    }

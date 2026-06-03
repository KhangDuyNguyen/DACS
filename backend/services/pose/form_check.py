"""
Form quality checker — phát hiện các lỗi tư thế chi tiết.

Mỗi `check_*` function trả list[FormIssue] dict:
    {"issue": "knee_too_forward", "severity": "warn"|"info",
     "message": "Đầu gối vượt mũi chân"}

Severity:
    - warn: lỗi đáng chú ý, có thể gây chấn thương → voice cảnh báo
    - info: gợi ý cải thiện, không nguy hiểm → chỉ hiện text

Caller pass `keypoints` dict {jid: {"x", "y", "z", "visibility"}}
và `angles` dict (đã compute trong analyzer).
"""
from __future__ import annotations

from typing import Any


# MediaPipe Pose 33-point indexes
HIP_L, HIP_R = 23, 24
KNEE_L, KNEE_R = 25, 26
ANK_L, ANK_R = 27, 28
SHO_L, SHO_R = 11, 12
ELB_L, ELB_R = 13, 14


def _kp(kps: list[dict], idx: int) -> dict | None:
    """Helper lấy keypoint an toàn."""
    if 0 <= idx < len(kps):
        p = kps[idx]
        if (p.get("visibility") or 0) >= 0.3:
            return p
    return None


# ============================================================================
# SQUAT form checks
# ============================================================================
def check_squat(kps: list[dict], angles: dict) -> list[dict]:
    issues: list[dict] = []

    # 1. Đầu gối vượt mũi chân (knee_x > ankle_x — selfie mirror chú ý!)
    # Heuristic đơn giản: so sánh knee vs ankle theo trục x (đứng nhìn ngang)
    knee_l, ank_l = _kp(kps, KNEE_L), _kp(kps, ANK_L)
    if knee_l and ank_l:
        # Selfie/front view: x bên trái nhỏ hơn. Nếu knee.x lệch ankle.x quá nhiều → forward
        if abs(knee_l["x"] - ank_l["x"]) > 0.08:  # 8% width
            issues.append({
                "issue": "knee_forward_left",
                "severity": "warn",
                "message": "Gối trái vượt quá mũi chân — lùi mông ra sau",
            })

    knee_r, ank_r = _kp(kps, KNEE_R), _kp(kps, ANK_R)
    if knee_r and ank_r:
        if abs(knee_r["x"] - ank_r["x"]) > 0.08:
            issues.append({
                "issue": "knee_forward_right",
                "severity": "warn",
                "message": "Gối phải vượt quá mũi chân — lùi mông ra sau",
            })

    # 2. Lưng cong (góc hông quá gập về trước)
    hip = angles.get("hip_line")
    if hip is not None and hip < 60:
        issues.append({
            "issue": "back_arched",
            "severity": "info",
            "message": "Lưng đang gập về trước — ngẩng ngực, giữ thẳng",
        })

    # 3. Không xuống đủ sâu (cảnh báo qua min_angle trong state — caller xử lý)
    avg_knee = ((angles.get("left_knee") or 180) + (angles.get("right_knee") or 180)) / 2
    if 100 < avg_knee < 130:
        issues.append({
            "issue": "shallow_squat",
            "severity": "info",
            "message": "Hạ sâu hơn — đùi song song mặt sàn",
        })

    return issues


# ============================================================================
# PUSH-UP form checks
# ============================================================================
def check_pushup(kps: list[dict], angles: dict) -> list[dict]:
    issues: list[dict] = []

    # Hông võng (hip_line < 165° = lưng cong xuống)
    hip = angles.get("hip_line")
    if hip is not None and hip < 165:
        issues.append({
            "issue": "hip_sag",
            "severity": "warn",
            "message": "Hông đang võng — siết core, giữ thân thẳng",
        })

    # Hông chổng cao (hip > 200° trong góc đo này không hợp lý — nhưng đặt threshold cứng)
    if hip is not None and hip > 200:
        issues.append({
            "issue": "hip_high",
            "severity": "info",
            "message": "Hông quá cao — hạ thấp về thẳng hàng vai-hông-gót",
        })

    # Không xuống đủ sâu (avg elbow > 100°)
    avg_elbow = ((angles.get("left_elbow") or 180) + (angles.get("right_elbow") or 180)) / 2
    if 100 < avg_elbow < 140:
        issues.append({
            "issue": "shallow_pushup",
            "severity": "info",
            "message": "Hạ sâu hơn — khuỷu ~90° là đẹp",
        })

    return issues


# ============================================================================
# PLANK form checks
# ============================================================================
def check_plank(kps: list[dict], angles: dict) -> list[dict]:
    issues: list[dict] = []

    hip = angles.get("hip_line")
    if hip is None:
        return issues

    deviation = abs(180 - hip)
    if deviation < 5:
        return issues  # Hoàn hảo

    if hip < 160:
        issues.append({
            "issue": "hip_sag",
            "severity": "warn",
            "message": "Hông võng xuống — siết core, nâng hông lên",
        })
    elif hip > 195:
        issues.append({
            "issue": "hip_high",
            "severity": "info",
            "message": "Hông chổng cao — hạ xuống thẳng hàng",
        })
    elif deviation > 10:
        issues.append({
            "issue": "hip_drift",
            "severity": "info",
            "message": "Giữ thân thẳng hơn",
        })

    return issues


# ============================================================================
# LUNGE form checks
# ============================================================================
def check_lunge(kps: list[dict], angles: dict) -> list[dict]:
    issues: list[dict] = []

    # Gối trước vượt mũi chân — heuristic giống squat
    for side, knee_idx, ank_idx in [
        ("trái", KNEE_L, ANK_L),
        ("phải", KNEE_R, ANK_R),
    ]:
        knee, ank = _kp(kps, knee_idx), _kp(kps, ank_idx)
        if knee and ank:
            if abs(knee["x"] - ank["x"]) > 0.10:
                issues.append({
                    "issue": f"knee_forward_{side}",
                    "severity": "warn",
                    "message": f"Gối {side} vượt mũi chân — lùi gối lại",
                })

    # Lưng cong
    hip = angles.get("hip_line")
    if hip is not None and hip < 60:
        issues.append({
            "issue": "back_arched",
            "severity": "info",
            "message": "Giữ lưng thẳng, không gập về trước",
        })

    return issues


# ============================================================================
# BICEP CURL form checks
# ============================================================================
def check_bicep_curl(kps: list[dict], angles: dict) -> list[dict]:
    issues: list[dict] = []

    # Khuỷu tay nhô ra trước (so sánh elbow x với shoulder x)
    sho_l, elb_l = _kp(kps, SHO_L), _kp(kps, ELB_L)
    if sho_l and elb_l:
        if abs(elb_l["x"] - sho_l["x"]) > 0.08:
            issues.append({
                "issue": "elbow_drift_left",
                "severity": "warn",
                "message": "Khuỷu tay trái nhô ra — kẹp sát thân",
            })

    sho_r, elb_r = _kp(kps, SHO_R), _kp(kps, ELB_R)
    if sho_r and elb_r:
        if abs(elb_r["x"] - sho_r["x"]) > 0.08:
            issues.append({
                "issue": "elbow_drift_right",
                "severity": "warn",
                "message": "Khuỷu tay phải nhô ra — kẹp sát thân",
            })

    # Curl không đủ peak
    avg_elbow = ((angles.get("left_elbow") or 180) + (angles.get("right_elbow") or 180)) / 2
    if 60 < avg_elbow < 90:
        issues.append({
            "issue": "shallow_curl",
            "severity": "info",
            "message": "Co thêm — đỉnh ~30°-50°",
        })

    return issues


# ============================================================================
# Dispatch
# ============================================================================
_DISPATCH = {
    "squat":      check_squat,
    "push-up":    check_pushup,
    "pushup":     check_pushup,
    "push_up":    check_pushup,
    "plank":      check_plank,
    "lunge":      check_lunge,
    "bicep-curl": check_bicep_curl,
    "bicep_curl": check_bicep_curl,
    "bicepcurl":  check_bicep_curl,
}


def check_form(exercise: str, kps: list[dict], angles: dict) -> list[dict]:
    """Public dispatch — trả list issues. Empty nếu form OK hoặc bài chưa hỗ trợ."""
    fn = _DISPATCH.get((exercise or "").lower())
    if fn is None:
        return []
    try:
        return fn(kps, angles)
    except Exception:
        return []  # Best-effort, không crash analyzer

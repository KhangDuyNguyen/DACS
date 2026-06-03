"""
Bicep curl rep counter — góc khuỷu tay.

Curl logic: tay duỗi (extension >160°) → curl lên (peak <50°) → +1 rep khi duỗi lại.

State: {phase: 'extended'|'curled', reps: int, min_angle: float}
"""
from __future__ import annotations

from ..scorer import score_from_target


def count_bicep_curl(angle_elbow: float, state: dict) -> tuple[int, str, float]:
    """
    Args:
        angle_elbow: average góc khuỷu của 2 tay (caller tính sẵn)
    """
    phase = state.get("phase", "extended")
    reps = state.get("reps", 0)
    min_angle = state.get("min_angle", 180.0)

    # Tay co lên peak
    if angle_elbow < 50 and phase == "extended":
        phase = "curled"
        min_angle = angle_elbow
        feedback = "Đẹp peak! Hạ chậm xuống"
    elif angle_elbow < min_angle and phase == "curled":
        min_angle = angle_elbow
        feedback = "Co thêm — siết bicep"
    # Tay duỗi hết → đếm 1 rep
    elif angle_elbow > 160 and phase == "curled":
        phase = "extended"
        reps += 1
        feedback = f"+1 rep! Tổng: {reps}"
        min_angle = 180.0
    else:
        if phase == "extended":
            feedback = "Sẵn sàng — co tay lên"
        else:
            feedback = "Hạ chậm — kiểm soát"

    score = score_from_target(min_angle, target=35.0, tolerance=1.0)
    state.update({"phase": phase, "reps": reps, "min_angle": min_angle})
    return reps, feedback, score

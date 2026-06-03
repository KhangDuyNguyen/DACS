"""
Lunge rep counter — đếm theo góc gối chân trước (alternating).

State: {phase: 'up'|'down', reps: int, leading_leg: 'left'|'right', min_angle: float}

Heuristic:
    - "down" khi gối trước < 100° (lunge depth)
    - "up" khi gối trước > 160° (đứng thẳng) → +1 rep, đổi leading_leg
    - Score: gần 90° = 100 điểm
"""
from __future__ import annotations

from ..scorer import score_from_target


def count_lunge(angle_front_knee: float, state: dict) -> tuple[int, str, float]:
    """
    Args:
        angle_front_knee: average góc gối chân đang ở trước (caller xác định)
        state: persistent state

    Returns: (reps, feedback, score)
    """
    phase = state.get("phase", "up")
    reps = state.get("reps", 0)
    leading = state.get("leading_leg", "right")
    min_angle = state.get("min_angle", 180.0)

    if angle_front_knee < 100 and phase == "up":
        phase = "down"
        min_angle = angle_front_knee
        feedback = f"Tốt! Hạ chân {leading} xuống sâu hơn"
    elif angle_front_knee < min_angle and phase == "down":
        min_angle = angle_front_knee
        if angle_front_knee > 95:
            feedback = "Hạ thêm — gối ~90°"
        else:
            feedback = "Đẹp! Giữ một nhịp"
    elif angle_front_knee > 160 and phase == "down":
        phase = "up"
        reps += 1
        # Đổi chân leading (khuyến khích cân bằng 2 bên)
        leading = "left" if leading == "right" else "right"
        feedback = f"+1 rep! Tổng: {reps}. Tiếp chân {leading}"
        min_angle = 180.0
    else:
        feedback = (f"Sẵn sàng — bước chân {leading} ra trước"
                    if phase == "up" else "Đứng thẳng dậy")

    score = score_from_target(min_angle, target=90.0, tolerance=1.5)
    state.update({
        "phase": phase, "reps": reps,
        "leading_leg": leading, "min_angle": min_angle,
    })
    return reps, feedback, score

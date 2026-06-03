"""Push-up rep counter — state machine theo góc khuỷu tay."""
from __future__ import annotations

from ..scorer import score_pushup


def count_pushup(angle_elbow: float, state: dict) -> tuple[int, str, float]:
    """
    Đếm rep push-up dựa trên góc khuỷu.
    State: {phase: 'up'|'down', reps: int, min_angle: float}
    """
    phase = state.get("phase", "up")
    reps = state.get("reps", 0)
    min_angle = state.get("min_angle", 180.0)

    if angle_elbow < 90 and phase == "up":
        phase = "down"
        min_angle = angle_elbow
        feedback = "Hạ xuống! Giữ thân thẳng"
    elif angle_elbow < min_angle and phase == "down":
        min_angle = angle_elbow
        feedback = "Tốt!"
    elif angle_elbow > 160 and phase == "down":
        phase = "up"
        reps += 1
        feedback = f"+1 rep! Tổng: {reps}"
        min_angle = 180.0
    else:
        feedback = "Tư thế plank cao, sẵn sàng" if phase == "up" else "Đẩy lên!"

    score = score_pushup(min_angle)
    state.update({"phase": phase, "reps": reps, "min_angle": min_angle})
    return reps, feedback, score

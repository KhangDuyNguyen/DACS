"""Squat rep counter — state machine theo góc gối."""
from __future__ import annotations

from ..scorer import score_squat


def count_squat(angle_knee: float, state: dict) -> tuple[int, str, float]:
    """
    Đếm rep squat dựa trên góc gối.
    State: {phase: 'up'|'down', reps: int, min_angle: float}
    """
    phase = state.get("phase", "up")
    reps = state.get("reps", 0)
    min_angle = state.get("min_angle", 180.0)

    if angle_knee < 100 and phase == "up":
        phase = "down"
        min_angle = angle_knee
        feedback = "Tốt! Giữ tư thế xuống"
    elif angle_knee < min_angle and phase == "down":
        min_angle = angle_knee
        feedback = "Xuống thêm chút nữa..." if angle_knee > 90 else "Hoàn hảo!"
    elif angle_knee > 160 and phase == "down":
        phase = "up"
        reps += 1
        feedback = f"+1 rep! Tổng: {reps}"
        min_angle = 180.0
    else:
        feedback = "Đứng thẳng, chuẩn bị xuống" if phase == "up" else "Đứng thẳng dậy"

    score = score_squat(min_angle)
    state.update({"phase": phase, "reps": reps, "min_angle": min_angle})
    return reps, feedback, score

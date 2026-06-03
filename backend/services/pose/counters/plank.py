"""Plank — đếm thời gian giữ + form score theo góc hông."""
from __future__ import annotations

from ..scorer import score_plank


def evaluate_plank(angle_hip: float, state: dict) -> tuple[int, str, float]:
    """
    State: {seconds: float}. Mỗi frame ~ 100ms → cộng dồn 0.1s.
    Reps = số giây giữ.
    """
    seconds = state.get("seconds", 0) + 0.1
    deviation = abs(180 - angle_hip)

    if deviation < 10:
        feedback = "Giữ thân thẳng!"
    elif angle_hip < 160:
        feedback = "Hạ hông xuống!"
    else:
        feedback = "Nâng hông lên!"

    score = score_plank(angle_hip)
    state.update({"seconds": seconds})
    return int(seconds), feedback, score

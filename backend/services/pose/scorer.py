"""Form scoring helpers — convert góc khớp → điểm 0-100."""
from __future__ import annotations


def score_from_target(angle_value: float, target: float, tolerance: float = 1.0) -> float:
    """
    Score 0-100 dựa trên độ lệch giữa angle hiện tại và target.
    Tolerance = "1 độ chênh = X điểm trừ" — default 1:1.
    """
    deviation = abs(angle_value - target)
    score = 100 - deviation * tolerance
    return float(max(0, min(100, int(score))))


def score_squat(min_knee_angle: float) -> float:
    """Squat hoàn hảo khi gối ~90°."""
    return score_from_target(min_knee_angle, target=90.0, tolerance=1.0)


def score_pushup(min_elbow_angle: float) -> float:
    """Push-up đẹp khi khuỷu tay ~75°."""
    return score_from_target(min_elbow_angle, target=75.0, tolerance=1.0)


def score_plank(hip_angle: float) -> float:
    """Plank: lưng thẳng = hip ~180°. Mỗi 1° lệch trừ 2 điểm."""
    return score_from_target(hip_angle, target=180.0, tolerance=2.0)

"""
Pose package — split từ pose_service.py monolithic (Giai đoạn 2).

Submodules:
    loader     — model init (legacy/tasks API), auto-download, dummy fallback
    geometry   — _angle, _decode_b64_image
    scorer     — score helper functions
    counters/  — rep counter cho từng bài (squat, pushup, plank)

Public API: `analyze_frame(b64_frame, exercise, state)` — re-export từ đây
để tương thích với router cũ `from ..services.pose_service import analyze_frame`
qua facade `services/pose_service.py`.
"""
from .analyzer import analyze_frame

__all__ = ["analyze_frame"]

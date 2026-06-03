"""
Pose service — facade thin re-export từ package `pose/`.

Giai đoạn 2: monolithic module này được tách thành package:
    pose/loader.py     — model init
    pose/geometry.py   — _angle, decode
    pose/scorer.py     — score helpers
    pose/counters/     — squat, pushup, plank
    pose/analyzer.py   — orchestrate

Code cũ `from ..services.pose_service import analyze_frame` vẫn work qua re-export.
"""
from .pose.analyzer import analyze_frame  # noqa: F401
from .pose import loader as _loader

# Backward-compat exports — test_pose.py và pose-session.js có thể inspect mode
_MP_AVAILABLE = _loader.MP_AVAILABLE
_MP_MODE = _loader.MP_MODE
_MP_ERROR = _loader.MP_ERROR

__all__ = ["analyze_frame"]

"""
MediaPipe model loader — legacy `mp.solutions` hoặc Tasks API `mp_vision.PoseLandmarker`.
Auto-download model file lần đầu chạy. Fallback dummy mode khi không khả dụng.
"""
from __future__ import annotations

import urllib.request
from pathlib import Path

from ...logger import get_logger

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# State (module-level singletons)
# ---------------------------------------------------------------------------
MP_AVAILABLE: bool = False
MP_MODE: str | None = None        # "legacy" | "tasks" | None
MP_ERROR: str | None = None
_pose_legacy = None
_pose_tasks = None

_MODEL_DIR = Path(__file__).parent.parent.parent / "models"
_MODEL_FILE = _MODEL_DIR / "pose_landmarker_lite.task"
_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_lite/float16/latest/pose_landmarker_lite.task"
)


# ---------------------------------------------------------------------------
# Optional imports
# ---------------------------------------------------------------------------
try:
    import numpy as np  # noqa
    import cv2  # noqa
    import mediapipe as mp
    _CV_OK = True
except Exception as e:
    _CV_OK = False
    MP_ERROR = f"numpy/cv2/mediapipe import failed: {type(e).__name__}: {e}"
    log.warning("MediaPipe imports failed", extra={"err": MP_ERROR})


def _ensure_model_file() -> bool:
    """Download model nếu chưa có. Trả True nếu file tồn tại."""
    if _MODEL_FILE.exists() and _MODEL_FILE.stat().st_size > 1000:
        return True
    try:
        _MODEL_DIR.mkdir(parents=True, exist_ok=True)
        log.info("Downloading pose landmarker model", extra={"url": _MODEL_URL})
        urllib.request.urlretrieve(_MODEL_URL, _MODEL_FILE)
        size_mb = _MODEL_FILE.stat().st_size / (1024 * 1024)
        log.info("Model saved", extra={"path": str(_MODEL_FILE), "size_mb": round(size_mb, 1)})
        return _MODEL_FILE.exists()
    except Exception as e:
        log.error("Model download FAILED", extra={"err": repr(e)})
        return False


def _init_legacy() -> bool:
    """mp.solutions.pose.Pose() — chỉ có trên mediapipe legacy (Python <=3.12)."""
    global _pose_legacy, MP_ERROR
    if not hasattr(mp, "solutions"):
        return False
    try:
        _mp_pose = mp.solutions.pose
        _pose_legacy = _mp_pose.Pose(
            static_image_mode=False, model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.5, min_tracking_confidence=0.5,
        )
        return True
    except Exception as e:
        MP_ERROR = f"legacy init failed: {type(e).__name__}: {e}"
        return False


def _init_tasks() -> bool:
    """Tasks API — yêu cầu file .task model. Cần cho Python 3.13+."""
    global _pose_tasks, MP_ERROR
    if not hasattr(mp, "tasks"):
        return False
    if not _ensure_model_file():
        MP_ERROR = f"Model file not available: {_MODEL_FILE}"
        return False
    try:
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision as mp_vision
        base_opts = mp_python.BaseOptions(model_asset_path=str(_MODEL_FILE))
        opts = mp_vision.PoseLandmarkerOptions(
            base_options=base_opts,
            running_mode=mp_vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        _pose_tasks = mp_vision.PoseLandmarker.create_from_options(opts)
        return True
    except Exception as e:
        MP_ERROR = f"tasks init failed: {type(e).__name__}: {e}"
        return False


# ---------------------------------------------------------------------------
# Init at import time (mirror behavior cũ)
# ---------------------------------------------------------------------------
if _CV_OK:
    if _init_legacy():
        MP_AVAILABLE = True
        MP_MODE = "legacy"
        log.info("MediaPipe ready (LEGACY mp.solutions.pose)")
    elif _init_tasks():
        MP_AVAILABLE = True
        MP_MODE = "tasks"
        log.info("MediaPipe ready (TASKS PoseLandmarker)")
    else:
        log.warning("MediaPipe NOT available — fallback dummy mode",
                    extra={"reason": MP_ERROR})


# ---------------------------------------------------------------------------
# Public accessors — `analyzer.py` dùng để dispatch
# ---------------------------------------------------------------------------
def detector_legacy():
    return _pose_legacy


def detector_tasks():
    return _pose_tasks

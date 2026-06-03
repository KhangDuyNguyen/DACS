"""Hình học pose — tính góc khớp, decode ảnh."""
from __future__ import annotations

import base64
import math


def angle(a: tuple[float, float], b: tuple[float, float],
          c: tuple[float, float]) -> float:
    """Góc tại điểm b giữa vector ba và bc, đơn vị độ."""
    ax, ay = a[0] - b[0], a[1] - b[1]
    cx, cy = c[0] - b[0], c[1] - b[1]
    dot = ax * cx + ay * cy
    mag = math.hypot(ax, ay) * math.hypot(cx, cy)
    if mag == 0:
        return 0.0
    cos_v = max(-1.0, min(1.0, dot / mag))
    return math.degrees(math.acos(cos_v))


def decode_b64_image(b64: str):
    """Decode base64 jpeg → np.ndarray BGR. Raises ValueError nếu lỗi."""
    # Lazy imports — module này có thể được import trước khi cv2/numpy ready
    import cv2
    import numpy as np

    if "," in b64:  # strip "data:image/jpeg;base64,"
        b64 = b64.split(",", 1)[1]
    try:
        raw = base64.b64decode(b64)
    except Exception as e:
        raise ValueError(f"Base64 không hợp lệ: {e}")
    arr = np.frombuffer(raw, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Không decode được ảnh")
    return img

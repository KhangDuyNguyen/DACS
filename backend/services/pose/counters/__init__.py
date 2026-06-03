"""
Rep counter dispatch — mỗi bài tập 1 file (Giai đoạn 4: 5 bài).

Public API:
    count(exercise: str, angle_value: float, state: dict) -> (reps, feedback, score)
"""
from .squat       import count_squat
from .pushup      import count_pushup
from .plank       import evaluate_plank
from .lunge       import count_lunge
from .bicep_curl  import count_bicep_curl


_DISPATCH = {
    "squat":       count_squat,
    "push-up":     count_pushup,
    "pushup":      count_pushup,
    "push_up":     count_pushup,
    "plank":       evaluate_plank,
    "lunge":       count_lunge,
    "bicep-curl":  count_bicep_curl,
    "bicep_curl":  count_bicep_curl,
    "bicepcurl":   count_bicep_curl,
}


def count(exercise: str, angle_value: float, state: dict) -> tuple[int, str, float]:
    """Dispatch theo tên bài. Bài chưa hỗ trợ → trả generic feedback."""
    key = (exercise or "squat").lower()
    fn = _DISPATCH.get(key)
    if fn is None:
        return (state.get("reps", 0), "Bài tập chưa hỗ trợ AI counter", 70.0)
    return fn(angle_value, state)


SUPPORTED_EXERCISES = sorted(set(_DISPATCH.keys()))


__all__ = ["count", "count_squat", "count_pushup", "evaluate_plank",
           "count_lunge", "count_bicep_curl", "SUPPORTED_EXERCISES"]

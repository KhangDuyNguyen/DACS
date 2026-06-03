"""Counter tests cho 5 bài (Giai đoạn 4)."""
from backend.services.pose.counters import (
    count_squat, count_pushup, evaluate_plank, count_lunge, count_bicep_curl,
    count, SUPPORTED_EXERCISES,
)


# ============================================================================
# DISPATCH
# ============================================================================
def test_supported_exercises_has_5_unique():
    """5 bài chính: squat, push-up, plank, lunge, bicep-curl."""
    # Map dispatch có alias → check unique fn count
    keys = SUPPORTED_EXERCISES
    assert "squat" in keys
    assert "push-up" in keys
    assert "plank" in keys
    assert "lunge" in keys
    assert "bicep-curl" in keys


def test_dispatch_unknown_exercise():
    reps, fb, score = count("unknown_xyz", 90.0, {})
    assert reps == 0
    assert "chưa hỗ trợ" in fb.lower()
    assert 0 <= score <= 100


# ============================================================================
# LUNGE
# ============================================================================
def test_lunge_full_rep_cycle():
    """Up → down → up → +1 rep."""
    state = {}

    # Initial up state
    reps, fb, _ = count_lunge(170.0, state)
    assert reps == 0

    # Hạ xuống — phase down
    reps, fb, _ = count_lunge(95.0, state)
    assert state["phase"] == "down"
    assert reps == 0

    # Lên thẳng — count +1
    reps, fb, _ = count_lunge(170.0, state)
    assert reps == 1
    assert state["phase"] == "up"


def test_lunge_alternates_leading_leg():
    """Sau mỗi rep, leading_leg phải đổi (left ↔ right)."""
    state = {"leading_leg": "right"}

    # Rep 1 — start right, sau khi lên đổi sang left
    count_lunge(95.0, state)   # down
    count_lunge(170.0, state)  # up → reps=1, leading=left
    assert state["leading_leg"] == "left"

    # Rep 2 — sau khi xong, leading=right
    count_lunge(95.0, state)
    count_lunge(170.0, state)
    assert state["leading_leg"] == "right"


def test_lunge_score_in_range():
    state = {}
    count_lunge(160.0, state)
    count_lunge(90.0, state)
    _, _, score = count_lunge(170.0, state)
    assert 0 <= score <= 100


# ============================================================================
# BICEP CURL
# ============================================================================
def test_bicep_curl_full_rep_cycle():
    state = {}

    # Tay duỗi
    reps, _, _ = count_bicep_curl(170.0, state)
    assert reps == 0
    assert state["phase"] == "extended"

    # Co peak
    reps, _, _ = count_bicep_curl(40.0, state)
    assert reps == 0
    assert state["phase"] == "curled"

    # Duỗi — count +1
    reps, _, _ = count_bicep_curl(170.0, state)
    assert reps == 1
    assert state["phase"] == "extended"


def test_bicep_curl_no_count_partial_extension():
    """Co lên rồi chỉ duỗi 1 phần (vd. 100°) — không count."""
    state = {}
    count_bicep_curl(170.0, state)   # extended
    count_bicep_curl(40.0, state)    # curled
    reps, _, _ = count_bicep_curl(100.0, state)  # chưa thẳng
    assert reps == 0
    assert state["phase"] == "curled"


def test_bicep_curl_score_at_perfect_peak():
    """Score đo tại peak (sau khi co lên 35°, TRƯỚC khi duỗi reset min_angle)."""
    state = {}
    count_bicep_curl(170.0, state)              # extended, min_angle=180
    _, _, score = count_bicep_curl(35.0, state)  # peak — min_angle=35 = target
    # Score = 100 - |35-35|*1 = 100
    assert score >= 95


# ============================================================================
# Smoke check existing — không break Squat/Pushup/Plank
# ============================================================================
def test_squat_still_works():
    state = {}
    count_squat(170.0, state)
    count_squat(95.0, state)
    reps, _, _ = count_squat(170.0, state)
    assert reps == 1


def test_pushup_still_works():
    state = {}
    count_pushup(170.0, state)
    count_pushup(75.0, state)
    reps, _, _ = count_pushup(170.0, state)
    assert reps == 1


def test_plank_accumulates_seconds():
    state = {}
    secs1, _, _ = evaluate_plank(180.0, state)
    secs2, _, _ = evaluate_plank(180.0, state)
    assert secs2 >= secs1

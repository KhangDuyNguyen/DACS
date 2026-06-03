"""Form quality checker tests (Giai đoạn 4)."""
from backend.services.pose.form_check import (
    check_squat, check_pushup, check_plank, check_lunge, check_bicep_curl,
    check_form,
)


# Helper — build keypoints với visibility OK
def _kp(x, y, vis=0.9):
    return {"x": x, "y": y, "z": 0, "visibility": vis}


def _empty_kps():
    return [_kp(0.5, 0.5) for _ in range(33)]


# ============================================================================
# DISPATCH
# ============================================================================
def test_check_form_unknown_returns_empty():
    issues = check_form("unknown", _empty_kps(), {})
    assert issues == []


def test_check_form_dispatch_squat():
    """Squat với góc tốt — empty issues."""
    kps = _empty_kps()
    # Knee right behind ankle (selfie x diff small)
    kps[25] = _kp(0.4, 0.7)   # left knee
    kps[27] = _kp(0.4, 0.9)   # left ankle
    kps[26] = _kp(0.6, 0.7)
    kps[28] = _kp(0.6, 0.9)
    angles = {"left_knee": 90, "right_knee": 90, "hip_line": 90}
    issues = check_form("squat", kps, angles)
    # Có thể có shallow_squat nếu rơi giữa range, nhưng không có knee_forward
    assert not any(i["issue"].startswith("knee_forward") for i in issues)


# ============================================================================
# SQUAT form
# ============================================================================
def test_squat_detects_knee_forward():
    """Knee x lệch ankle x > 0.08 → warn."""
    kps = _empty_kps()
    kps[25] = _kp(0.5, 0.7)   # left knee
    kps[27] = _kp(0.3, 0.9)   # left ankle (lệch 0.2)
    kps[26] = _kp(0.6, 0.7)
    kps[28] = _kp(0.6, 0.9)
    issues = check_squat(kps, {"left_knee": 90, "right_knee": 90, "hip_line": 90})
    knee_issues = [i for i in issues if "knee_forward" in i["issue"]]
    assert len(knee_issues) >= 1
    assert knee_issues[0]["severity"] == "warn"


def test_squat_detects_back_arched():
    """hip_line < 60 → info."""
    issues = check_squat(_empty_kps(), {"left_knee": 90, "right_knee": 90, "hip_line": 50})
    back = [i for i in issues if i["issue"] == "back_arched"]
    assert len(back) == 1


def test_squat_detects_shallow():
    """Avg knee 100-130 → info."""
    issues = check_squat(_empty_kps(), {"left_knee": 115, "right_knee": 115, "hip_line": 90})
    shallow = [i for i in issues if i["issue"] == "shallow_squat"]
    assert len(shallow) == 1


# ============================================================================
# PUSH-UP form
# ============================================================================
def test_pushup_detects_hip_sag():
    issues = check_pushup(_empty_kps(), {
        "left_elbow": 90, "right_elbow": 90, "hip_line": 150,
    })
    sag = [i for i in issues if i["issue"] == "hip_sag"]
    assert len(sag) == 1
    assert sag[0]["severity"] == "warn"


def test_pushup_no_issue_perfect():
    """Tư thế đẹp — empty issues."""
    issues = check_pushup(_empty_kps(), {
        "left_elbow": 90, "right_elbow": 90, "hip_line": 180,
    })
    # Có thể empty hoặc chỉ có shallow_pushup nếu elbow trong dải info
    assert not any(i["issue"] == "hip_sag" for i in issues)


# ============================================================================
# PLANK form
# ============================================================================
def test_plank_perfect_no_issues():
    issues = check_plank(_empty_kps(), {"hip_line": 180})
    assert issues == []


def test_plank_detects_hip_sag():
    issues = check_plank(_empty_kps(), {"hip_line": 150})
    assert any(i["issue"] == "hip_sag" and i["severity"] == "warn" for i in issues)


def test_plank_detects_hip_high():
    issues = check_plank(_empty_kps(), {"hip_line": 200})
    assert any(i["issue"] == "hip_high" for i in issues)


# ============================================================================
# LUNGE + BICEP CURL form (sanity)
# ============================================================================
def test_lunge_detects_knee_forward():
    kps = _empty_kps()
    kps[25] = _kp(0.4, 0.6)  # knee left
    kps[27] = _kp(0.55, 0.9)  # ankle left (lệch 0.15)
    kps[26] = _kp(0.6, 0.6)
    kps[28] = _kp(0.6, 0.9)
    issues = check_lunge(kps, {"left_knee": 90, "right_knee": 170, "hip_line": 90})
    assert any("knee_forward" in i["issue"] for i in issues)


def test_bicep_curl_detects_elbow_drift():
    kps = _empty_kps()
    kps[11] = _kp(0.4, 0.3)  # left shoulder
    kps[13] = _kp(0.55, 0.5)  # left elbow (lệch 0.15)
    kps[12] = _kp(0.6, 0.3)
    kps[14] = _kp(0.6, 0.5)
    issues = check_bicep_curl(kps, {"left_elbow": 90, "right_elbow": 90})
    assert any("elbow_drift" in i["issue"] for i in issues)

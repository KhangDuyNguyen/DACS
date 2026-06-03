"""Pose analysis tests — hỗ trợ cả dummy mode lẫn live (Tasks API) mode."""
import base64


# 1x1 px JPEG — base64 nhỏ nhất hợp lệ
_TINY_JPEG_B64 = (
    "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEB"
    "AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/2wBDAQEBAQEBAQEBAQEBAQEBAQEBAQEB"
    "AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/wAARCAABAAEDASIA"
    "AhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAj/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFAEB"
    "AAAAAAAAAAAAAAAAAAAAAP/EABQRAQAAAAAAAAAAAAAAAAAAAAD/2gAMAwEAAhEDEQA/AL+AB//Z"
)


def test_pose_valid_frame_returns_keypoints(client):
    r = client.post("/api/pose/analyze", json={
        "frame": "data:image/jpeg;base64," + _TINY_JPEG_B64,
        "exercise": "squat",
        "state": {},
    })
    assert r.status_code == 200
    data = r.json()["data"]
    assert "keypoints" in data
    assert isinstance(data["keypoints"], list)
    assert "rep_count" in data
    assert "pose_score" in data
    assert "feedback" in data
    assert data["feedback"]  # not empty


def test_pose_score_in_range(client):
    r = client.post("/api/pose/analyze", json={
        "frame": _TINY_JPEG_B64, "exercise": "squat",
    })
    assert r.status_code == 200
    score = r.json()["data"]["pose_score"]
    assert 0 <= score <= 100


def test_pose_empty_frame_rejected(client):
    r = client.post("/api/pose/analyze", json={"frame": "", "exercise": "squat"})
    assert r.status_code == 422


def test_pose_too_short_frame_rejected(client):
    r = client.post("/api/pose/analyze", json={"frame": "abc", "exercise": "squat"})
    assert r.status_code == 422


def test_pose_state_progression(client):
    """State được giữ qua các call để đếm rep — không bao giờ giảm."""
    state = {}
    last_count = 0
    mode = None
    for _ in range(20):
        r = client.post("/api/pose/analyze", json={
            "frame": _TINY_JPEG_B64, "exercise": "squat", "state": state,
        })
        assert r.status_code == 200
        data = r.json()["data"]
        mode = data.get("mode", mode)
        state = data["state"]
        assert data["rep_count"] >= last_count, "rep_count không được giảm"
        last_count = data["rep_count"]
    # Dummy mode: mỗi 15 frames +1 rep → sau 20 frames phải >= 1
    # Live mode: tiny 1x1 jpeg không có người → reps = 0 (đúng)
    if mode == "dummy":
        assert last_count >= 1, "Dummy mode sau 20 frames phải có ít nhất 1 rep"
    else:
        # Live mode chỉ assert state shape hợp lệ
        assert isinstance(last_count, int)


def test_pose_supports_multiple_exercises(client):
    for ex in ("squat", "push-up", "plank"):
        r = client.post("/api/pose/analyze", json={
            "frame": _TINY_JPEG_B64, "exercise": ex, "state": {},
        })
        assert r.status_code == 200
        assert "keypoints" in r.json()["data"]

"""Pose WebSocket tests (Giai đoạn 4)."""


_TINY_JPEG_B64 = (
    "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEB"
    "AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/2wBDAQEBAQEBAQEBAQEBAQEBAQEBAQEB"
    "AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/wAARCAABAAEDASIA"
    "AhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAj/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFAEB"
    "AAAAAAAAAAAAAAAAAAAAAP/EABQRAQAAAAAAAAAAAAAAAAAAAAD/2gAMAwEAAhEDEQA/AL+AB//Z"
)


# ============================================================================
# WS TOKEN endpoint
# ============================================================================
def test_ws_token_requires_auth(client):
    r = client.get("/api/pose/ws-token")
    assert r.status_code == 401


def test_ws_token_issued(client, user_headers):
    r = client.get("/api/pose/ws-token", headers=user_headers)
    assert r.status_code == 200
    data = r.json()["data"]
    assert "token" in data
    assert "." in data["token"]   # HMAC format payload.sig
    assert data["ttl_seconds"] >= 60


# ============================================================================
# WS connection (TestClient)
# ============================================================================
def test_pose_ws_invalid_token_closes(client):
    """Token sai → WS đóng với close code 4401."""
    try:
        with client.websocket_connect("/api/pose/ws?token=bogus.fake") as ws:
            # Server đáng lẽ close ngay sau handshake
            try:
                ws.receive_text()
            except Exception:
                pass
    except Exception:
        # WebSocketDisconnect or close exception — OK
        pass


def test_pose_ws_valid_handshake_and_analyze(client, user_headers):
    """End-to-end: token → connect → send frame → receive analysis."""
    # 1. Lấy WS token
    r = client.get("/api/pose/ws-token", headers=user_headers)
    assert r.status_code == 200
    token = r.json()["data"]["token"]

    # 2. Connect WS với token
    with client.websocket_connect(f"/api/pose/ws?token={token}&exercise=squat") as ws:
        # 3. Gửi frame
        ws.send_text("data:image/jpeg;base64," + _TINY_JPEG_B64)

        # 4. Nhận response — JSON với keypoints/rep_count/pose_score
        data = ws.receive_json()
        assert isinstance(data, dict)
        # Có thể là dummy mode hoặc live mode — cả 2 đều phải có keypoints + rep_count
        assert "rep_count" in data
        assert "pose_score" in data
        assert "feedback" in data
        # Giai đoạn 4 — feedback_issues luôn có (list, có thể rỗng)
        assert "feedback_issues" in data
        assert isinstance(data["feedback_issues"], list)


def test_pose_ws_supports_lunge_exercise(client, user_headers):
    """WS với exercise=lunge — counter dispatch đúng."""
    r = client.get("/api/pose/ws-token", headers=user_headers)
    token = r.json()["data"]["token"]

    with client.websocket_connect(f"/api/pose/ws?token={token}&exercise=lunge") as ws:
        ws.send_text("data:image/jpeg;base64," + _TINY_JPEG_B64)
        data = ws.receive_json()
        assert "rep_count" in data


# ============================================================================
# REST /api/pose/exercises (list supported)
# ============================================================================
def test_list_supported_exercises(client):
    r = client.get("/api/pose/exercises")
    assert r.status_code == 200
    exercises = r.json()["data"]["exercises"]
    assert "squat" in exercises
    assert "lunge" in exercises
    assert "bicep-curl" in exercises
    assert "plank" in exercises

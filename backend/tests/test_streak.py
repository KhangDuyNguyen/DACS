"""Streak logic tests (Giai đoạn 3)."""
from datetime import date, datetime, timedelta


def test_streak_no_sessions(client):
    """User không có session nào → streak=0."""
    from backend.services.streak_service import compute_streak
    # admin (user_id=1) trong seed không có session
    assert compute_streak(user_id=1) == 0


def test_streak_seed_user_has_5(client):
    """vana@ (user_id=2) trong seed có 5 sessions liên tiếp gần nhất."""
    from backend.services.streak_service import compute_streak
    streak = compute_streak(user_id=2)
    # Có thể là 5 hoặc 4 tuỳ ngày test chạy (boundary giữa today/yesterday)
    assert streak >= 4
    assert streak <= 5


def test_streak_resets_on_gap():
    """Skip > 1 ngày → streak reset."""
    from backend.db.conn import get_conn, exec_sql
    from backend.services.streak_service import compute_streak

    today = datetime.utcnow().date()

    # Tạo user temp + session cách 5 ngày trước (gap > 1 ngày so với today)
    with get_conn() as conn:
        cur = exec_sql(conn,
            "INSERT INTO Users (Username, Email, PasswordHash, Role) "
            "VALUES (?, ?, ?, 'User')",
            ("streak_gap", "streak_gap@test.com", "hash", ))
        # SQLite cursor.lastrowid
        from backend.db.conn import last_id
        uid = last_id(conn, cur)

        old_session = (datetime.utcnow() - timedelta(days=5)).isoformat()
        exec_sql(conn,
            "INSERT INTO WorkoutSessions (UserID, ExerciseID, StartTime, EndTime, TotalReps, AvgFormScore, CaloriesBurned) "
            "VALUES (?, ?, ?, ?, 0, 0, 0)",
            (uid, 1, old_session, old_session))

    # Streak = 0 vì session cách >1 ngày
    assert compute_streak(user_id=uid, today=today) == 0


def test_streak_consecutive_days():
    """3 ngày liên tiếp (today, yesterday, day before) → streak = 3."""
    from backend.db.conn import get_conn, exec_sql, last_id
    from backend.services.streak_service import compute_streak

    today = datetime.utcnow().date()

    with get_conn() as conn:
        cur = exec_sql(conn,
            "INSERT INTO Users (Username, Email, PasswordHash, Role) "
            "VALUES (?, ?, ?, 'User')",
            ("streak_3", "streak_3@test.com", "hash"))
        uid = last_id(conn, cur)

        for d in range(3):
            ts = (datetime.utcnow() - timedelta(days=d)).isoformat()
            exec_sql(conn,
                "INSERT INTO WorkoutSessions (UserID, ExerciseID, StartTime, EndTime, TotalReps, AvgFormScore, CaloriesBurned) "
                "VALUES (?, ?, ?, ?, 0, 0, 0)",
                (uid, 1, ts, ts))

    assert compute_streak(user_id=uid, today=today) == 3


def test_streak_multiple_sessions_same_day():
    """Nhiều session cùng ngày → streak vẫn = 1 (tính ngày unique)."""
    from backend.db.conn import get_conn, exec_sql, last_id
    from backend.services.streak_service import compute_streak

    today = datetime.utcnow().date()
    with get_conn() as conn:
        cur = exec_sql(conn,
            "INSERT INTO Users (Username, Email, PasswordHash, Role) "
            "VALUES (?, ?, ?, 'User')",
            ("streak_dup", "streak_dup@test.com", "hash"))
        uid = last_id(conn, cur)
        # 3 session cùng hôm nay
        for _ in range(3):
            ts = datetime.utcnow().isoformat()
            exec_sql(conn,
                "INSERT INTO WorkoutSessions (UserID, ExerciseID, StartTime, EndTime, TotalReps, AvgFormScore, CaloriesBurned) "
                "VALUES (?, ?, ?, ?, 0, 0, 0)",
                (uid, 1, ts, ts))

    assert compute_streak(user_id=uid, today=today) == 1


def test_streak_updated_on_create_session(client, user_headers):
    """Tạo session qua API → UserProgress.StreakDays được auto-update."""
    r = client.post("/api/sessions", headers=user_headers, json={
        "exercise_id": 1, "total_reps": 10,
        "avg_form_score": 80, "calories_burned": 50,
        "duration_minutes": 5,
    })
    assert r.status_code == 200
    data = r.json()["data"]
    assert "streak_days" in data
    assert isinstance(data["streak_days"], int)
    assert data["streak_days"] >= 1


def test_session_with_rep_logs_writes_pose_rep_logs(client, user_headers):
    """Giai đoạn 3 — submit rep_logs → PoseRepLogs có row mới."""
    from backend.db.conn import get_conn, q_one

    r = client.post("/api/sessions", headers=user_headers, json={
        "exercise_id": 1, "total_reps": 2,
        "avg_form_score": 88, "calories_burned": 12,
        "duration_minutes": 1,
        "rep_logs": [
            {"rep_number": 1, "pose_score": 85,
             "joint_angles": {"left_knee": 92.5, "right_knee": 90.1},
             "feedback_note": "Tốt!"},
            {"rep_number": 2, "pose_score": 91,
             "joint_angles": {"left_knee": 90.0, "right_knee": 89.5},
             "feedback_note": "Hoàn hảo"},
        ],
    })
    assert r.status_code == 200
    sid = r.json()["data"]["session_id"]

    with get_conn() as conn:
        row = q_one(conn,
            "SELECT COUNT(*) AS c FROM PoseRepLogs WHERE SessionID=?", (sid,))
    assert row["c"] == 2

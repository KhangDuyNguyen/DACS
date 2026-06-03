"""Exercises + Sessions + Progress tests."""


def test_list_exercises_returns_data(client):
    r = client.get("/api/exercises")
    assert r.status_code == 200
    data = r.json()["data"]
    assert isinstance(data, list)
    assert len(data) >= 5


def test_filter_exercises_by_category(client):
    r = client.get("/api/exercises?category=Squat")
    assert r.status_code == 200
    data = r.json()["data"]
    assert all(e["Category"] == "Squat" for e in data)


def test_filter_exercises_by_difficulty(client):
    r = client.get("/api/exercises?difficulty=2")
    assert r.status_code == 200
    data = r.json()["data"]
    assert all(e["DifficultyLevel"] == 2 for e in data)


def test_get_exercise_detail(client):
    r = client.get("/api/exercises/1")
    assert r.status_code == 200
    assert r.json()["data"]["ExerciseID"] == 1


def test_get_nonexistent_exercise(client):
    r = client.get("/api/exercises/9999")
    assert r.status_code == 404


def test_create_session_success(client, user_headers):
    r = client.post("/api/sessions", headers=user_headers, json={
        "exercise_id": 1,
        "total_reps": 12,
        "avg_form_score": 85.5,
        "calories_burned": 50,
        "duration_minutes": 5.5,
    })
    assert r.status_code == 200
    assert "session_id" in r.json()["data"]


def test_create_session_missing_field(client, user_headers):
    # Thiếu total_reps
    r = client.post("/api/sessions", headers=user_headers, json={
        "exercise_id": 1, "avg_form_score": 80, "calories_burned": 40
    })
    assert r.status_code == 422


def test_create_session_unauthorized(client):
    r = client.post("/api/sessions", json={
        "exercise_id": 1, "total_reps": 10, "avg_form_score": 80, "calories_burned": 30
    })
    assert r.status_code == 401


def test_get_session_history(client, user_headers):
    # User 2 — có sessions trong seed
    r = client.get("/api/sessions/2", headers=user_headers)
    assert r.status_code == 200
    body = r.json()["data"]
    assert "items" in body
    assert "total" in body


def test_session_history_other_user_forbidden(client, user_headers):
    # User 2 cố xem lịch sử user 3
    r = client.get("/api/sessions/3", headers=user_headers)
    assert r.status_code == 403


def test_session_history_admin_can_see_any(client, admin_headers):
    r = client.get("/api/sessions/2", headers=admin_headers)
    assert r.status_code == 200


def test_get_progress(client, user_headers):
    r = client.get("/api/progress/2?days=7", headers=user_headers)
    assert r.status_code == 200
    body = r.json()["data"]
    assert "summary" in body
    assert "daily" in body
    assert "current_streak" in body["summary"]


def test_post_progress(client, user_headers):
    r = client.post("/api/progress/2", headers=user_headers, json={
        "weight": 72.5, "body_fat": 17.0, "total_calories": 250, "workout_count": 1
    })
    assert r.status_code == 200

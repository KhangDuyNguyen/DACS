"""Workout sessions repository."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from ..db.conn import get_conn, q_one, q_all, exec_sql, last_id
from ..db.dialect import paginate


def create(user_id: int, exercise_id: int, total_reps: int,
           avg_form_score: float, calories_burned: float,
           duration_minutes: Optional[float], notes: Optional[str]) -> int:
    start_time = datetime.utcnow().isoformat()
    duration = duration_minutes if duration_minutes is not None else 0
    end_time = (datetime.utcnow() + timedelta(minutes=duration)).isoformat()

    with get_conn() as conn:
        cur = exec_sql(conn,
            "INSERT INTO WorkoutSessions "
            "(UserID, ExerciseID, StartTime, EndTime, TotalReps, AvgFormScore, CaloriesBurned, Notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, exercise_id, start_time, end_time,
             total_reps, avg_form_score, calories_burned, notes),
        )
        return last_id(conn, cur)


def list_by_user(user_id: int, page: int = 1, size: int = 20) -> list[dict]:
    """Giai đoạn 3 — chỉ trả session chưa bị soft-delete."""
    base_sql = (
        "SELECT s.*, e.Name AS ExerciseName, e.Category "
        "FROM WorkoutSessions s "
        "LEFT JOIN Exercises e ON s.ExerciseID = e.ExerciseID "
        "WHERE s.UserID=? AND s.DeletedAt IS NULL"
    )
    sql = paginate(base_sql, page, size, order_by="s.StartTime DESC")
    with get_conn() as conn:
        return q_all(conn, sql, (user_id,))


def count_total_by_user(user_id: int) -> int:
    with get_conn() as conn:
        row = q_one(conn,
            "SELECT COUNT(*) AS c FROM WorkoutSessions "
            "WHERE UserID=? AND DeletedAt IS NULL",
            (user_id,))
        return row["c"] if row else 0


def soft_delete(session_id: int) -> None:
    """Giai đoạn 3 — đánh dấu DeletedAt."""
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE WorkoutSessions SET DeletedAt=? WHERE SessionID=?",
            (datetime.utcnow().isoformat(), session_id))

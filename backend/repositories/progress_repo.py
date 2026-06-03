"""User progress repository."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

from ..db.conn import get_conn, q_one, q_all, exec_sql


def list_by_user_days(user_id: int, days: int = 30) -> list[dict]:
    cutoff = (datetime.utcnow() - timedelta(days=days)).date().isoformat()
    with get_conn() as conn:
        return q_all(conn,
            "SELECT * FROM UserProgress "
            "WHERE UserID=? AND RecordDate >= ? "
            "ORDER BY RecordDate ASC",
            (user_id, cutoff))


def find_by_user_date(user_id: int, record_date: str) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn,
            "SELECT * FROM UserProgress WHERE UserID=? AND RecordDate=?",
            (user_id, record_date))


def upsert_today(user_id: int, weight: Optional[float] = None,
                 body_fat: Optional[float] = None,
                 total_calories: float = 0, workout_count: int = 0,
                 streak_days: Optional[int] = None) -> None:
    """
    Insert hoặc update record cho hôm nay (UNIQUE UserID+RecordDate).
    Side-effect: nếu có `weight`, cũng cập nhật `Users.CurrentWeight` cache (Giai đoạn 3).
    """
    today = date.today().isoformat()
    existing = find_by_user_date(user_id, today)
    with get_conn() as conn:
        if existing:
            sets = []
            values: list = []
            if weight is not None:
                sets.append("Weight=?"); values.append(weight)
            if body_fat is not None:
                sets.append("BodyFat=?"); values.append(body_fat)
            if total_calories:
                sets.append("TotalCalories=TotalCalories+?"); values.append(total_calories)
            if workout_count:
                sets.append("WorkoutCount=WorkoutCount+?"); values.append(workout_count)
            if streak_days is not None:
                sets.append("StreakDays=?"); values.append(streak_days)
            if sets:
                values.append(existing["ProgressID"])
                exec_sql(conn,
                    f"UPDATE UserProgress SET {', '.join(sets)} WHERE ProgressID=?",
                    tuple(values))
        else:
            exec_sql(conn,
                "INSERT INTO UserProgress "
                "(UserID, RecordDate, Weight, BodyFat, TotalCalories, WorkoutCount, StreakDays) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user_id, today, weight, body_fat, total_calories, workout_count,
                 streak_days or 0))

        # Cập nhật cache CurrentWeight ở Users (Giai đoạn 3)
        if weight is not None:
            exec_sql(conn,
                "UPDATE Users SET CurrentWeight=? WHERE UserID=?",
                (weight, user_id))


def increment_today_workout(user_id: int, calories: float) -> None:
    """Tăng workout_count + total_calories cho hôm nay (gọi sau khi tạo session)."""
    upsert_today(user_id, total_calories=calories, workout_count=1)

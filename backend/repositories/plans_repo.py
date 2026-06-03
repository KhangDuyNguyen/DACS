"""Workout Plans repository (Giai đoạn 4)."""
from __future__ import annotations

from typing import Optional

from ..db.conn import get_conn, q_one, q_all, exec_sql, last_id


# ============================================================================
# PLANS
# ============================================================================
def list_active_plans() -> list[dict]:
    """Public — trả tất cả plan IsActive."""
    with get_conn() as conn:
        return q_all(conn,
            "SELECT * FROM WorkoutPlans WHERE IsActive=1 ORDER BY Difficulty ASC, Name ASC")


def get_plan_with_exercises(plan_id: int) -> Optional[dict]:
    """Plan + all exercises (JOIN PlanExercises + Exercises) grouped by day."""
    with get_conn() as conn:
        plan = q_one(conn, "SELECT * FROM WorkoutPlans WHERE PlanID=?", (plan_id,))
        if not plan:
            return None
        rows = q_all(conn,
            "SELECT pe.PlanID, pe.ExerciseID, pe.DayOfWeek, pe.Sets, pe.Reps, pe.OrderIndex, "
            "e.Name AS ExerciseName, e.Category, e.Description, e.DifficultyLevel, "
            "e.CaloriesPerRep, e.VideoURL "
            "FROM WorkoutPlanExercises pe "
            "INNER JOIN Exercises e ON pe.ExerciseID = e.ExerciseID "
            "WHERE pe.PlanID=? "
            "ORDER BY pe.DayOfWeek ASC, pe.OrderIndex ASC",
            (plan_id,))
    plan["exercises"] = rows
    return plan


def create_plan(name: str, description: Optional[str], difficulty: int,
                duration_weeks: int, image_url: Optional[str]) -> int:
    with get_conn() as conn:
        cur = exec_sql(conn,
            "INSERT INTO WorkoutPlans (Name, Description, Difficulty, DurationWeeks, ImageURL, IsActive) "
            "VALUES (?, ?, ?, ?, ?, 1)",
            (name, description, difficulty, duration_weeks, image_url))
        return last_id(conn, cur)


def add_exercise_to_plan(plan_id: int, exercise_id: int, day_of_week: int,
                         sets: int, reps: int, order_index: int) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "INSERT INTO WorkoutPlanExercises "
            "(PlanID, ExerciseID, DayOfWeek, Sets, Reps, OrderIndex) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (plan_id, exercise_id, day_of_week, sets, reps, order_index))


# ============================================================================
# USER PLANS — enrollment + tracking
# ============================================================================
def get_user_active_plan(user_id: int) -> Optional[dict]:
    """Plan active hiện tại của user (Completed=0). Có thể NULL."""
    with get_conn() as conn:
        return q_one(conn,
            "SELECT up.UserID, up.PlanID, up.StartedAt, up.CurrentDay, up.Completed, "
            "p.Name, p.Description, p.Difficulty, p.DurationWeeks, p.ImageURL "
            "FROM UserPlans up "
            "INNER JOIN WorkoutPlans p ON up.PlanID = p.PlanID "
            "WHERE up.UserID=? AND up.Completed=0 "
            "ORDER BY up.StartedAt DESC",
            (user_id,))


def find_user_plan(user_id: int, plan_id: int) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn,
            "SELECT * FROM UserPlans WHERE UserID=? AND PlanID=?",
            (user_id, plan_id))


def enroll(user_id: int, plan_id: int) -> None:
    """INSERT UserPlans. Caller phải check chưa enroll."""
    with get_conn() as conn:
        exec_sql(conn,
            "INSERT INTO UserPlans (UserID, PlanID, CurrentDay, Completed) "
            "VALUES (?, ?, 1, 0)",
            (user_id, plan_id))


def update_current_day(user_id: int, plan_id: int, current_day: int) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE UserPlans SET CurrentDay=? WHERE UserID=? AND PlanID=?",
            (current_day, user_id, plan_id))


def mark_completed(user_id: int, plan_id: int) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE UserPlans SET Completed=1 WHERE UserID=? AND PlanID=?",
            (user_id, plan_id))


def list_user_history(user_id: int) -> list[dict]:
    """Tất cả plans user đã/đang theo (kể cả completed)."""
    with get_conn() as conn:
        return q_all(conn,
            "SELECT up.*, p.Name, p.Difficulty, p.DurationWeeks "
            "FROM UserPlans up "
            "INNER JOIN WorkoutPlans p ON up.PlanID = p.PlanID "
            "WHERE up.UserID=? "
            "ORDER BY up.StartedAt DESC",
            (user_id,))
